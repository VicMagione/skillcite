"""Cliente HTTP base: timeout, retry limitado, erros tipados e log estruturado."""
from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from app.config import Settings
from app.errors import ContractViolation, ServiceTimeout, ServiceUnavailable
from app.logging_utils import log_event


class BaseServiceClient:
    service_name = "BASE"

    def __init__(self, base_url: str, path: str, settings: Settings,
                 transport: httpx.BaseTransport | None = None):
        self.settings = settings
        self.url_path = path
        # `transport` permite injetar mocks (httpx.MockTransport) sem rede.
        self._client = httpx.Client(
            base_url=base_url,
            timeout=settings.timeout_seconds,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _post_json(self, payload: dict[str, Any]) -> tuple[dict[str, Any], float]:
        attempts = self.settings.max_retries + 1
        last_exc: Exception | None = None
        for attempt in range(1, attempts + 1):
            start = time.perf_counter()
            try:
                resp = self._client.post(self.url_path, json=payload)
                latency = (time.perf_counter() - start) * 1000
                if resp.status_code >= 500:
                    raise ServiceUnavailable(self.service_name, f"HTTP {resp.status_code}", resp.status_code)
                if resp.status_code >= 400:
                    # 4xx não adianta tentar de novo.
                    err = ServiceUnavailable(self.service_name, f"HTTP {resp.status_code}", resp.status_code)
                    log_event("service_error", logging.ERROR, service=self.service_name,
                              kind=err.kind, status=resp.status_code, attempt=attempt)
                    raise err
                try:
                    data = resp.json()
                except ValueError as exc:
                    raise ContractViolation(self.service_name, "corpo da resposta não é JSON") from exc
                if not isinstance(data, dict):
                    raise ContractViolation(self.service_name, "resposta JSON não é um objeto")
                log_event("service_ok", service=self.service_name, latency_ms=round(latency, 1), attempt=attempt)
                return data, latency
            except httpx.TimeoutException as exc:
                last_exc = ServiceTimeout(self.service_name, f"timeout após {self.settings.timeout_seconds}s")
                last_exc.__cause__ = exc
            except httpx.TransportError as exc:
                last_exc = ServiceUnavailable(self.service_name, f"falha de conexão: {exc.__class__.__name__}")
                last_exc.__cause__ = exc
            except ServiceUnavailable as exc:
                if exc.status_code is not None and exc.status_code < 500:
                    raise
                last_exc = exc
            # chegou aqui = falha transitória
            log_event("service_error", logging.WARNING, service=self.service_name,
                      kind=getattr(last_exc, "kind", "error"), attempt=attempt, of=attempts)
            if attempt < attempts:
                time.sleep(self.settings.retry_backoff_seconds * attempt)
        assert last_exc is not None
        log_event("service_failed", logging.ERROR, service=self.service_name,
                  kind=getattr(last_exc, "kind", "error"), message=str(last_exc))
        raise last_exc
