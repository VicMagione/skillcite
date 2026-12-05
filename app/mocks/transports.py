"""Mocks dos microsserviços via httpx.MockTransport (sem rede, sem porta, sem Docker).

Modos (iguais aos de Settings): TP1 standalone|repo|embedded, TP2 generic|search. Os modos embedded/search
reproduzem o formato REAL do serviço do TP2 (POST /skills/recommend -> methods.supervised_tp1; GET /search).

Faults suportados (variável SIMULATE_FAULT ou parâmetro `fault`):
  TP1_TIMEOUT, TP1_UNAVAILABLE (HTTP 503), TP1_INVALID (200 fora do contrato), TP1_CONN_ERROR
  TP2_TIMEOUT, TP2_UNAVAILABLE, TP2_INVALID, TP2_CONN_ERROR
"""
from __future__ import annotations

import json

import httpx

from app.mocks.fixtures import (TP1_DEFAULT, TP1_RULES, TP2_DEFAULT, TP2_RULES, normalize,
                                tp1_embedded_payload, tp1_repo_payload, tp2_search_payload)

KNOWN_FAULTS = {f"{s}_{k}" for s in ("TP1", "TP2") for k in ("TIMEOUT", "UNAVAILABLE", "INVALID", "CONN_ERROR")}


def _apply_fault(service: str, fault: str | None, request: httpx.Request) -> httpx.Response | None:
    if not fault:
        return None
    if fault not in KNOWN_FAULTS:
        raise ValueError(f"SIMULATE_FAULT desconhecido: {fault!r}. Válidos: {sorted(KNOWN_FAULTS)}")
    if not fault.startswith(service + "_"):
        return None
    kind = fault.split("_", 1)[1]
    if kind == "TIMEOUT":
        raise httpx.ReadTimeout("mock: timeout simulado", request=request)
    if kind == "CONN_ERROR":
        raise httpx.ConnectError("mock: conexão recusada", request=request)
    if kind == "UNAVAILABLE":
        return httpx.Response(503, json={"detail": {"code": "SERVICE_UNAVAILABLE", "message": "mock: serviço indisponível"}})
    if kind == "INVALID":
        return httpx.Response(200, json={"unexpected": "payload"})
    return None


def _match(text: str, rules, default):
    t = normalize(text)
    for keywords, response in rules:
        if any(normalize(k) in t for k in keywords):
            return response
    return default


def _body(request: httpx.Request) -> dict:
    try:
        body = json.loads(request.content or b"{}")
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _bad_int(value, lo: int, hi: int) -> bool:
    try:
        return not lo <= int(value) <= hi
    except (TypeError, ValueError):
        return True


def mock_tp1_transport(fault: str | None = None, mode: str = "standalone") -> httpx.MockTransport:
    path = "/skills/recommend" if mode == "embedded" else "/predict"

    def handler(request: httpx.Request) -> httpx.Response:
        if (r := _apply_fault("TP1", fault, request)) is not None:
            return r
        if request.method != "POST" or request.url.path != path:
            return httpx.Response(404, json={"detail": "not found"})
        body = _body(request)
        if mode == "embedded":
            q = body.get("query")
            if not isinstance(q, str) or not q.strip():
                return httpx.Response(400, json={"detail": {"code": "INVALID_QUERY", "message": "O campo 'query' não pode ser vazio."}})
            return httpx.Response(200, json=tp1_embedded_payload(q, _match(q, TP1_RULES, TP1_DEFAULT), int(body.get("top_n", 5))))
        if mode == "repo":
            t = body.get("enunciado")
            if not isinstance(t, str) or not t.strip():   # pydantic do TP1 real: 422 com lista em `detail`
                return httpx.Response(422, json={"detail": [{"loc": ["body", "enunciado"], "msg": "Value error, enunciado não pode ser vazio", "type": "value_error"}]})
            return httpx.Response(200, json=tp1_repo_payload(t, _match(t, TP1_RULES, TP1_DEFAULT)))
        if not isinstance(body.get("text"), str) or not body["text"].strip():
            return httpx.Response(422, json={"detail": "text obrigatório"})
        return httpx.Response(200, json=_match(body["text"], TP1_RULES, TP1_DEFAULT))
    return httpx.MockTransport(handler)


def mock_tp2_transport(fault: str | None = None, mode: str = "generic") -> httpx.MockTransport:
    path = "/skills/recommend" if mode == "generic" else "/search"

    def handler(request: httpx.Request) -> httpx.Response:
        if (r := _apply_fault("TP2", fault, request)) is not None:
            return r
        expected = "POST" if mode == "generic" else "GET"
        if request.method != expected or request.url.path != path:
            return httpx.Response(404, json={"detail": "not found"})
        if mode == "search":
            q, k = request.url.params.get("q", ""), request.url.params.get("k", "3")
            if not q.strip():
                return httpx.Response(400, json={"detail": {"code": "INVALID_QUERY", "message": "O parâmetro 'q' não pode ser vazio."}})
            if _bad_int(k, 1, 20):   # o /search real responde 422 no formato padrão do FastAPI
                return httpx.Response(422, json={"detail": [{"loc": ["query", "k"], "msg": "k fora de 1..20", "type": "value_error"}]})
            return httpx.Response(200, json=tp2_search_payload(q, _match(q, TP2_RULES, TP2_DEFAULT), int(k)))
        body = _body(request)
        if not isinstance(body.get("query"), str) or not body["query"].strip() or _bad_int(body.get("k", 0), 1, 20):
            return httpx.Response(422, json={"detail": "query/k inválidos"})
        # o contrato do esqueleto não tem snippet: o modo generic o omite
        results = [{k: v for k, v in row.items() if k != "snippet"} for row in _match(body["query"], TP2_RULES, TP2_DEFAULT)]
        return httpx.Response(200, json={"results": results[: int(body["k"])]})
    return httpx.MockTransport(handler)
