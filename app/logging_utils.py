"""Log estruturado (JSON por linha) — usado nos casos de falha (caso 6) e na observabilidade.

`request_id`: quem orquestra a requisição chama `request_context()`; todo `log_event` feito dentro
do bloco (e o header `X-Request-ID` enviado pelos clientes) carrega o mesmo identificador.
Nunca registre consulta completa, chaves ou tokens aqui.
"""
from __future__ import annotations

import contextlib
import contextvars
import json
import logging
import time
import uuid
from typing import Iterator

logger = logging.getLogger("tp3")
# httpx loga a URL completa em INFO; no modo `search` (GET /search?q=...) isso gravaria a consulta do
# usuário. Os eventos estruturados do TP3 (log_event) já cobrem latência/erros sem o texto.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
_request_id: contextvars.ContextVar[str | None] = contextvars.ContextVar("tp3_request_id", default=None)


def current_request_id() -> str | None:
    return _request_id.get()


@contextlib.contextmanager
def request_context(request_id: str | None = None) -> Iterator[str]:
    """Associa um request_id (gerado se omitido) a tudo que for logado/chamado dentro do bloco."""
    rid = request_id or uuid.uuid4().hex[:12]
    token = _request_id.set(rid)
    try:
        yield rid
    finally:
        _request_id.reset(token)


def log_event(event: str, level: int = logging.INFO, **fields) -> None:
    payload = {"ts": round(time.time(), 3), "event": event}
    if (rid := _request_id.get()) is not None:
        payload["request_id"] = rid
    payload.update(fields)
    logger.log(level, json.dumps(payload, ensure_ascii=False, default=str))
