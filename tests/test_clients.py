"""Clientes HTTP funcionando contra os mocks (sem rede)."""
import json

import httpx
import pytest

from app.clients import TP1Client, TP2Client, build_clients
from app.config import Settings
from app.errors import ContractViolation, ServiceRejected, ServiceTimeout, ServiceUnavailable
from tests.conftest import make_clients


def test_tp1_predict(tp1):
    c = tp1.predict("Encontre dois números em uma lista ordenada que somam um valor específico k.")
    assert "Two Pointers" in c.skills and c.top_score >= 0.6


def test_tp2_recommend_respects_k(tp2):
    r = tp2.recommend("Encontre dois números em uma lista ordenada que somam k", k=2)
    assert len(r.results) == 2 and r.results[0].title.startswith("Two Sum")


def test_tp2_uses_default_k_from_settings(settings):
    sent = {}

    def handler(req):
        sent.update(json.loads(req.content))
        return httpx.Response(200, json={"results": []})
    with TP2Client(settings.tp2_url, settings.tp2_path, settings, transport=httpx.MockTransport(handler)) as c:
        c.recommend("qualquer")
    assert sent == {"query": "qualquer", "k": settings.retrieval_k}


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_input_rejected_locally(tp1, tp2, text):
    with pytest.raises(ValueError):
        tp1.predict(text)
    with pytest.raises(ValueError):
        tp2.recommend(text)


def test_request_shape_matches_contract(settings):
    seen = {}

    def handler(req):
        seen["method"], seen["path"], seen["body"] = req.method, req.url.path, json.loads(req.content)
        return httpx.Response(200, json={"skills": [], "scores": {}})
    with TP1Client("http://localhost:8001", "/predict", settings, transport=httpx.MockTransport(handler)) as c:
        c.predict("olá")
    assert seen == {"method": "POST", "path": "/predict", "body": {"text": "olá"}}


# ---------- falhas / degradação ----------
@pytest.mark.parametrize("fault,exc,kind", [
    ("TP1_TIMEOUT", ServiceTimeout, "timeout"),
    ("TP1_CONN_ERROR", ServiceUnavailable, "connection"),
    ("TP1_UNAVAILABLE", ServiceUnavailable, "http_status"),
    ("TP1_INVALID", ContractViolation, "invalid_response"),
])
def test_tp1_faults_raise_typed_errors(settings, fault, exc, kind):
    tp1, _ = make_clients(settings, fault)
    with pytest.raises(exc) as ei:
        tp1.predict("Encontre o menor caminho em um grafo de cidades.")
    assert ei.value.service == "TP1" and ei.value.kind == kind
    assert "indisponível" in ei.value.user_message()


def test_tp2_fault_does_not_affect_tp1(settings):
    tp1, tp2 = make_clients(settings, "TP2_TIMEOUT")
    assert tp1.predict("moedas troco").skills
    with pytest.raises(ServiceTimeout):
        tp2.recommend("moedas troco")


def test_retry_recovers_from_transient_5xx(settings):
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(503) if calls["n"] == 1 else httpx.Response(200, json={"results": []})
    with TP2Client("http://x", "/skills/recommend", settings, transport=httpx.MockTransport(handler)) as c:
        assert c.recommend("q").results == []
    assert calls["n"] == 2


def test_no_retry_on_4xx(settings):
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(422)
    with TP1Client("http://x", "/predict", settings, transport=httpx.MockTransport(handler)) as c:
        with pytest.raises(ServiceRejected) as ei:
            c.predict("q")
    assert calls["n"] == 1 and ei.value.status_code == 422 and ei.value.kind == "rejected"
    assert "recusou" in ei.value.user_message()   # 4xx não é "indisponível"


def test_retries_exhausted_counts_attempts(settings):
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        raise httpx.ConnectTimeout("t", request=req)
    with TP1Client("http://x", "/predict", settings, transport=httpx.MockTransport(handler)) as c:
        with pytest.raises(ServiceTimeout):
            c.predict("q")
    assert calls["n"] == settings.max_retries + 1


def test_non_json_body_is_contract_violation(settings):
    with TP1Client("http://x", "/predict", settings,
                   transport=httpx.MockTransport(lambda r: httpx.Response(200, text="<html>"))) as c:
        with pytest.raises(ContractViolation):
            c.predict("q")


def test_failure_emits_structured_log(settings, caplog):
    tp1, _ = make_clients(settings, "TP1_TIMEOUT")
    with caplog.at_level("INFO", logger="tp3"):
        with pytest.raises(ServiceTimeout):
            tp1.predict("grafo")
    events = [json.loads(r.message) for r in caplog.records if r.name == "tp3"]
    assert any(e["event"] == "service_failed" and e["service"] == "TP1" and e["kind"] == "timeout" for e in events)


# ---------- fábrica ----------
def test_factory_uses_mocks_when_enabled():
    s = Settings(use_mock_services=True, retry_backoff_seconds=0.0)
    tp1, tp2 = build_clients(s)
    assert tp1.predict("troco moedas").skills and tp2.recommend("troco moedas").results


def test_factory_fault_from_settings():
    s = Settings(use_mock_services=True, simulate_fault="TP1_TIMEOUT", retry_backoff_seconds=0.0)
    tp1, _ = build_clients(s)
    with pytest.raises(ServiceTimeout):
        tp1.predict("x")


def test_unknown_fault_is_rejected():
    s = Settings(use_mock_services=True, simulate_fault="TP9_BOOM")
    tp1, _ = build_clients(s)
    with pytest.raises(ValueError):
        tp1.predict("x")
