"""Cliente HTTP base: timeout, retry limitado, erros tipados e log estruturado."""
from __future__ import annotations

import dataclasses
import logging
import time
from typing import Any, Callable, TypeVar

import httpx

from app.config import Settings
from app.errors import ContractViolation, ServiceRejected, ServiceTimeout, ServiceUnavailable
from app.logging_utils import current_request_id, log_event


T = TypeVar("T")

# Campos em que os serviços informam versão, em ordem de preferência:
# TP1 repo -> model_version; TP2 (/search e /skills/recommend) -> embedding_contract_version.
VERSION_KEYS = ("model_version", "service_version", "version", "embedding_contract_version")


def service_version(data: dict[str, Any]) -> str | None:
    """Versão declarada na resposta do serviço (None se o contrato não traz nenhuma)."""
    for key in VERSION_KEYS:
        v = data.get(key)
        if isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip():
            return str(v)[:64]
    return None


def error_detail(resp: httpx.Response) -> str:
    """Resume o corpo de erro do TP2 real: {"detail": {"code","message"}} (400) ou lista do FastAPI (422)."""
    try:
        body = resp.json()
    except ValueError:
        return ""
    d = body.get("detail", body) if isinstance(body, dict) else body
    if isinstance(d, dict):
        return " ".join(str(x) for x in (d.get("code"), d.get("message")) if x)[:200]
    if isinstance(d, list):
        return "; ".join(f"{'.'.join(str(p) for p in e.get('loc', []))}: {e.get('msg')}"
                         for e in d if isinstance(e, dict))[:200]
    return str(d)[:200]


class BaseServiceClient:
    service_name = "BASE"

    def __init__(self, base_url: str, path: str, settings: Settings,
                 transport: httpx.BaseTransport | None = None, mock: bool | None = None):
        self.settings = settings
        self.url_path = path
        # Identificação de mock nos logs: explícita ou inferida do transporte injetado.
        self.is_mock = isinstance(transport, httpx.MockTransport) if mock is None else mock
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

    def _log_contract_violation(self, exc: ContractViolation, status: int = 200) -> None:
        log_event("service_failed", logging.ERROR, service=self.service_name, mock=self.is_mock,
                  kind=exc.kind, status=status, message=str(exc))

    def _finish(self, parse: Callable[..., T], data: dict[str, Any], latency_ms: float, **kw) -> T:
        """Valida o corpo com `parse`; violação de contrato é logada (com request_id) antes de subir.
        O resultado leva a versão declarada pelo serviço."""
        try:
            result = parse(data, latency_ms, **kw)
        except ContractViolation as exc:
            self._log_contract_violation(exc)
            raise
        return dataclasses.replace(result, service_version=service_version(data))

    def _post_json(self, payload: dict[str, Any]) -> tuple[dict[str, Any], float]:
        return self._request("POST", json=payload)

    def _get_json(self, params: dict[str, Any]) -> tuple[dict[str, Any], float]:
        return self._request("GET", params=params)

    def _request(self, method: str, **kwargs) -> tuple[dict[str, Any], float]:
        headers = {"X-Request-ID": rid} if (rid := current_request_id()) else {}
        attempts = self.settings.max_retries + 1
        last_exc: Exception | None = None
        for attempt in range(1, attempts + 1):
            start = time.perf_counter()
            try:
                resp = self._client.request(method, self.url_path, headers=headers, **kwargs)
                latency = (time.perf_counter() - start) * 1000
                detail = error_detail(resp) if resp.status_code >= 400 else ""
                if resp.status_code >= 500:
                    raise ServiceUnavailable(self.service_name, f"HTTP {resp.status_code} {detail}".strip(),
                                             resp.status_code)
                if resp.status_code >= 400:
                    # 4xx: requisição recusada; repetir não adianta.
                    err = ServiceRejected(self.service_name, f"HTTP {resp.status_code} {detail}".strip(),
                                          resp.status_code)
                    log_event("service_error", logging.ERROR, service=self.service_name, mock=self.is_mock,
                              kind=err.kind, status=resp.status_code, attempt=attempt, detail=detail)
                    raise err
                try:
                    data = resp.json()
                except ValueError as exc:
                    raise ContractViolation(self.service_name, "corpo da resposta não é JSON") from exc
                if not isinstance(data, dict):
                    raise ContractViolation(self.service_name, "resposta JSON não é um objeto")
                log_event("service_ok", service=self.service_name, mock=self.is_mock,
                          latency_ms=round(latency, 1), attempt=attempt, version=service_version(data))
                return data, latency
            except ContractViolation as exc:   # 2xx com corpo não JSON / não objeto: não repete
                self._log_contract_violation(exc, resp.status_code)
                raise
            except httpx.TimeoutException as exc:
                last_exc = ServiceTimeout(self.service_name, f"timeout após {self.settings.timeout_seconds}s")
                last_exc.__cause__ = exc
            except httpx.TransportError as exc:
                last_exc = ServiceUnavailable(self.service_name, f"falha de conexão: {exc.__class__.__name__}")
                last_exc.__cause__ = exc
            except ServiceUnavailable as exc:   # 5xx (4xx vira ServiceRejected e sobe direto)
                last_exc = exc
            # chegou aqui = falha transitória
            log_event("service_error", logging.WARNING, service=self.service_name, mock=self.is_mock,
                      kind=getattr(last_exc, "kind", "error"), attempt=attempt, of=attempts)
            if attempt < attempts:
                time.sleep(self.settings.retry_backoff_seconds * attempt)
        assert last_exc is not None
        log_event("service_failed", logging.ERROR, service=self.service_name, mock=self.is_mock,
                  kind=getattr(last_exc, "kind", "error"), message=str(last_exc))
        raise last_exc
