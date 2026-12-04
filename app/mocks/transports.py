"""Mocks dos microsserviços via httpx.MockTransport (sem rede, sem porta, sem Docker).

Faults suportados (variável SIMULATE_FAULT ou parâmetro `fault`):
  TP1_TIMEOUT, TP1_UNAVAILABLE (HTTP 503), TP1_INVALID (200 fora do contrato), TP1_CONN_ERROR
  TP2_TIMEOUT, TP2_UNAVAILABLE, TP2_INVALID, TP2_CONN_ERROR
"""
from __future__ import annotations

import json

import httpx

from app.mocks.fixtures import TP1_DEFAULT, TP1_RULES, TP2_DEFAULT, TP2_RULES, normalize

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
        return httpx.Response(503, json={"detail": "service unavailable"})
    if kind == "INVALID":
        return httpx.Response(200, json={"unexpected": "payload"})
    return None


def _match(text: str, rules, default):
    t = normalize(text)
    for keywords, response in rules:
        if any(normalize(k) in t for k in keywords):
            return response
    return default


def mock_tp1_transport(fault: str | None = None) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        if (r := _apply_fault("TP1", fault, request)) is not None:
            return r
        if request.method != "POST" or request.url.path != "/predict":
            return httpx.Response(404, json={"detail": "not found"})
        body = json.loads(request.content or b"{}")
        if not isinstance(body.get("text"), str) or not body["text"].strip():
            return httpx.Response(422, json={"detail": "text obrigatório"})
        return httpx.Response(200, json=_match(body["text"], TP1_RULES, TP1_DEFAULT))
    return httpx.MockTransport(handler)


def mock_tp2_transport(fault: str | None = None) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        if (r := _apply_fault("TP2", fault, request)) is not None:
            return r
        if request.method != "POST" or request.url.path != "/skills/recommend":
            return httpx.Response(404, json={"detail": "not found"})
        body = json.loads(request.content or b"{}")
        if not isinstance(body.get("query"), str) or not body["query"].strip() or int(body.get("k", 0)) < 1:
            return httpx.Response(422, json={"detail": "query/k inválidos"})
        results = _match(body["query"], TP2_RULES, TP2_DEFAULT)
        return httpx.Response(200, json={"results": results[: int(body["k"])]})
    return httpx.MockTransport(handler)
