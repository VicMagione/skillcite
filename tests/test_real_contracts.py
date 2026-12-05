"""Contrato contra o formato REAL dos serviços (modos `embedded` e `search`) + observabilidade dos clientes.

`tp2_recommend_real.json` foi gerado pelo RecommenderService do próprio repositório do TP2;
`tp2_search_real.json` foi montado a partir de api/main.py (ver o campo `_provenance`).
"""
import json
import logging
from pathlib import Path

import httpx
import pytest
import yaml

from app.clients import TP1Client, TP2Client, build_clients
from app.config import Settings
from app.errors import ContractViolation, ServiceRejected, ServiceUnavailable
from app.logging_utils import request_context
from app.mocks.transports import mock_tp1_transport, mock_tp2_transport

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"
RECOMMEND = json.loads((FIX / "tp2_recommend_real.json").read_text(encoding="utf-8"))
SEARCH = json.loads((FIX / "tp2_search_real.json").read_text(encoding="utf-8"))
CASES = yaml.safe_load((ROOT / "evaluation" / "six-cases.yaml").read_text(encoding="utf-8"))["cases"]
REAL = Settings(tp1_mode="embedded", tp2_mode="search", retry_backoff_seconds=0.0, use_mock_services=True)


# ---------------- TP1 embedded (methods.supervised_tp1) ----------------
def test_tp1_embedded_real_payload_keeps_skill_meaning():
    c = TP1Client.parse_embedded_response(RECOMMEND)
    sup = RECOMMEND["methods"]["supervised_tp1"]["skills"]
    assert c.skills == [s["name"] for s in sup if s["above_threshold"]]       # só as previstas
    assert c.scores == {s["name"]: s["score"] for s in sup}                    # nomes e scores intactos
    assert "Stack" in c.scores and "Stack" not in c.skills                     # abaixo do limiar não vira skill


@pytest.mark.parametrize("mutate", [
    lambda d: d.pop("methods"),
    lambda d: d["methods"].pop("supervised_tp1"),
    lambda d: d["methods"]["supervised_tp1"].pop("skills"),
    lambda d: d["methods"]["supervised_tp1"]["skills"][0].update(score="alto"),
    lambda d: d["methods"]["supervised_tp1"]["skills"][0].update(score=1.5),
    lambda d: d["methods"]["supervised_tp1"]["skills"][0].update(above_threshold="sim"),
    lambda d: d["methods"]["supervised_tp1"]["skills"][0].pop("name"),
])
def test_tp1_embedded_contract_violations(mutate):
    bad = json.loads(json.dumps(RECOMMEND))
    mutate(bad)
    with pytest.raises(ContractViolation):
        TP1Client.parse_embedded_response(bad)


# ---------------- TP1 repo (API do repositório do TP1) ----------------
TP1_REPO_OK = {"skills": [{"skill": "Array", "confidence": 0.94}, {"skill": "Hash Table", "confidence": 0.71}],
               "model_version": "v1.0", "input_length": 120}


def test_tp1_repo_payload_keeps_skill_meaning():
    c = TP1Client.parse_repo_response(TP1_REPO_OK)
    assert c.skills == ["Array", "Hash Table"] and c.scores == {"Array": 0.94, "Hash Table": 0.71}
    assert c.top_score == 0.94 and TP1Client.parse_repo_response({"skills": []}).skills == []


@pytest.mark.parametrize("bad", [
    {}, {"skills": "Array"}, {"skills": ["Array"]},                       # formato do esqueleto não vale aqui
    {"skills": [{"skill": "A", "confidence": 1.2}]}, {"skills": [{"skill": "A", "confidence": "alta"}]},
    {"skills": [{"confidence": 0.9}]}, {"skills": [{"skill": "A"}]},
])
def test_tp1_repo_contract_violations(bad):
    with pytest.raises(ContractViolation):
        TP1Client.parse_repo_response(bad)


def test_tp1_repo_request_uses_enunciado_and_422_is_rejected():
    seen = []

    def handler(req):
        body = json.loads(req.content)
        seen.append((req.method, req.url.path, body))
        if not body["enunciado"].strip():
            return httpx.Response(422, json={"detail": [{"loc": ["body", "enunciado"], "msg": "enunciado não pode ser vazio"}]})
        return httpx.Response(200, json=TP1_REPO_OK)
    s = Settings(tp1_mode="repo", retry_backoff_seconds=0.0)
    with TP1Client("http://x", s.tp1_path, s, transport=httpx.MockTransport(handler)) as c:
        assert c.predict("lista de inteiros").skills == ["Array", "Hash Table"]
    assert seen == [("POST", "/predict", {"enunciado": "lista de inteiros"})]


# ---------------- TP2 search ----------------
def test_tp2_search_real_payload_to_evidence():
    r = TP2Client.parse_response(SEARCH, mode="search")
    assert [e.ref for e in r.results] == ["E1", "E2", "E3"]
    first = r.results[0]
    assert (first.id, first.title, first.rank) == (206, "Inverter Lista Encadeada", 1)
    assert first.snippet.startswith("Dada a cabeça") and first.topics == ["Linked List", "Recursion"]
    ref = first.as_reference()                                                  # forma do dossiê
    assert set(ref) >= {"id", "title", "snippet", "rank", "source_id"} and ref["id"] == "E1" and ref["source_id"] == "206"


def test_tp2_search_cited_evidences_match_returned_items():
    r = TP2Client.parse_response(SEARCH, mode="search")
    assert {e.id for e in r.results} == {i["exercise_id"] for i in SEARCH["results"]}


def test_tp2_search_sorts_dedups_and_ranks():
    data = {"results": [
        {"exercise_id": 2, "title_pt": "B", "similarity_score": 0.5, "snippet": "b"},
        {"exercise_id": 1, "title_pt": "A", "similarity_score": 0.9, "snippet": "a"},
        {"exercise_id": 1, "title_pt": "A (dup)", "similarity_score": 0.9, "snippet": "a"},
    ]}
    r = TP2Client.parse_response(data, mode="search")
    assert [(e.ref, e.id) for e in r.results] == [("E1", 1), ("E2", 2)]


@pytest.mark.parametrize("bad", [
    {"results": [{"id": 1, "title": "X", "score": 0.9}]},                       # nomes do modo generic no modo search
    {"results": [{"exercise_id": 1, "title_pt": "X", "similarity_score": "0.9"}]},
    {"results": [{"exercise_id": 1, "title_pt": "X", "similarity_score": 0.9, "snippet": 7}]},
    {"results": [{"exercise_id": 1, "title_pt": "X", "similarity_score": 0.9, "skills": "Array"}]},
])
def test_tp2_search_contract_violations(bad):
    with pytest.raises(ContractViolation):
        TP2Client.parse_response(bad, mode="search")


def test_tp2_search_empty_results_is_valid():
    assert TP2Client.parse_response({"results": []}, mode="search").results == []


# ---------------- requisições no formato real ----------------
def test_search_request_is_get_with_q_and_k():
    seen = {}

    def handler(req):
        seen.update(method=req.method, path=req.url.path, params=dict(req.url.params))
        return httpx.Response(200, json=SEARCH)
    with TP2Client(REAL.tp2_url, REAL.tp2_path, REAL, transport=httpx.MockTransport(handler)) as c:
        c.recommend("inverter lista encadeada", k=3)
    assert seen == {"method": "GET", "path": "/search", "params": {"q": "inverter lista encadeada", "k": "3"}}


def test_embedded_request_posts_query_and_top_n():
    seen = {}

    def handler(req):
        seen.update(method=req.method, path=req.url.path, body=json.loads(req.content))
        return httpx.Response(200, json=RECOMMEND)
    with TP1Client(REAL.tp1_url, REAL.tp1_path, REAL, transport=httpx.MockTransport(handler)) as c:
        c.predict("array0")
    assert seen == {"method": "POST", "path": "/skills/recommend", "body": {"query": "array0", "top_n": REAL.top_n}}


# ---------------- erros do TP2 real ----------------
def test_search_422_list_detail_is_rejected_not_unavailable():
    detail = [{"loc": ["query", "k"], "msg": "Input should be less than or equal to 20", "type": "less_than_equal"}]
    with TP2Client("http://x", "/search", REAL,
                   transport=httpx.MockTransport(lambda r: httpx.Response(422, json={"detail": detail}))) as c:
        with pytest.raises(ServiceRejected) as ei:
            c.recommend("q", k=5)
    assert ei.value.status_code == 422 and "query.k" in ei.value.message


def test_recommender_503_is_unavailable_with_code_and_retried():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(503, json={"detail": {"code": "SERVICE_UNAVAILABLE", "message": "Recomendador não inicializado."}})
    with TP1Client("http://x", "/skills/recommend", REAL, transport=httpx.MockTransport(handler)) as c:
        with pytest.raises(ServiceUnavailable) as ei:
            c.predict("q")
    assert calls["n"] == REAL.max_retries + 1 and "SERVICE_UNAVAILABLE" in ei.value.message


def test_k_out_of_range_rejected_locally(tp2):
    for k in (0, 21):
        with pytest.raises(ValueError):
            tp2.recommend("q", k=k)


# ---------------- observabilidade: request_id e mock ----------------
def test_request_id_header_and_logs(caplog):
    seen = {}

    def handler(req):
        seen["rid"] = req.headers.get("x-request-id")
        return httpx.Response(200, json=SEARCH)
    with TP2Client("http://x", "/search", REAL, transport=httpx.MockTransport(handler)) as c:
        with caplog.at_level(logging.INFO, logger="tp3"):
            with request_context("req-abc123"):
                c.recommend("q", k=3)
    ev = [json.loads(r.message) for r in caplog.records if r.name == "tp3"]
    assert seen["rid"] == "req-abc123"
    assert ev and all(e["request_id"] == "req-abc123" and e["mock"] is True for e in ev)   # MockTransport => mock=true


def test_real_transport_is_not_flagged_as_mock():
    s = Settings()
    tp1, _ = build_clients(s)
    assert tp1.is_mock is False
    tp1.close()


def test_no_request_header_outside_context():
    seen = {}

    def handler(req):
        seen["has"] = "x-request-id" in req.headers
        return httpx.Response(200, json={"results": []})
    with TP2Client("http://x", "/skills/recommend", Settings(), transport=httpx.MockTransport(handler)) as c:
        c.recommend("q")
    assert seen["has"] is False


# ---------------- seis casos também no formato real ----------------
@pytest.mark.parametrize("fault_free_modes", [("standalone", "generic"), ("repo", "search"), ("embedded", "search")],
                         ids=["esqueleto", "repo-tp1+search", "embedded+search"])
@pytest.mark.parametrize("case", [c for c in CASES if c["expected_decision"] == "RESPONDER"], ids=lambda c: f"caso{c['id']}")
def test_answerable_cases_in_both_contract_modes(case, fault_free_modes):
    m1, m2 = fault_free_modes
    s = Settings(tp1_mode=m1, tp2_mode=m2, use_mock_services=True, retry_backoff_seconds=0.0)
    tp1, tp2 = build_clients(s)
    cls, ev = tp1.predict(case["input_text"]), tp2.recommend(case["input_text"])
    assert set(cls.skills) & set(case["expected_skills"])
    assert ev.results and ev.top_score >= s.min_confidence_threshold
    assert [e.ref for e in ev.results][0] == "E1"
    if m2 == "search":
        assert all(e.snippet for e in ev.results)


def test_ood_and_ambiguous_in_real_modes():
    tp1, tp2 = build_clients(REAL)
    assert tp1.predict(CASES[4]["input_text"]).skills == [] and tp2.recommend(CASES[4]["input_text"]).results == []
    amb = tp1.predict(CASES[3]["input_text"])
    assert amb.skills == [] and amb.top_score < REAL.min_confidence_threshold   # abaixo do limiar do supervisionado


@pytest.mark.parametrize("tp1_mode", ["repo", "embedded"])
@pytest.mark.parametrize("fault,kind", [("TP1_TIMEOUT", "timeout"), ("TP1_UNAVAILABLE", "http_status"),
                                        ("TP1_INVALID", "invalid_response"), ("TP1_CONN_ERROR", "connection")])
def test_faults_in_real_modes(fault, kind, tp1_mode):
    from app.errors import ServiceError
    s = Settings(tp1_mode=tp1_mode, tp2_mode="search", use_mock_services=True, simulate_fault=fault, retry_backoff_seconds=0.0)
    tp1, tp2 = build_clients(s)
    with pytest.raises(ServiceError) as ei:
        tp1.predict("grafo")
    assert ei.value.kind == kind and tp2.recommend("grafo caminho").results   # TP2 não é afetado


def test_mock_transports_reject_wrong_route_in_real_modes():
    with httpx.Client(base_url="http://x", transport=mock_tp2_transport(mode="search")) as c:
        assert c.post("/skills/recommend", json={"query": "q", "k": 3}).status_code == 404
        assert c.get("/search", params={"q": "grafo", "k": 99}).status_code == 422
        assert c.get("/search", params={"q": " ", "k": 3}).json()["detail"]["code"] == "INVALID_QUERY"
    with httpx.Client(base_url="http://x", transport=mock_tp1_transport(mode="embedded")) as c:
        assert c.post("/predict", json={"text": "q"}).status_code == 404
    with httpx.Client(base_url="http://x", transport=mock_tp1_transport(mode="repo")) as c:
        assert c.post("/predict", json={"enunciado": "  "}).status_code == 422
        assert c.post("/predict", json={"text": "grafo"}).status_code == 422   # campo errado: o TP1 real exige `enunciado`


def test_query_text_never_reaches_logs_even_with_root_info(caplog):
    """GET /search leva a consulta na URL; o log do httpx (INFO) a gravaria. Ver app/logging_utils.py."""
    secret = "consulta-secreta-xyz"
    with caplog.at_level(logging.INFO):   # root em INFO, como em `logging.basicConfig(level=INFO)`
        with request_context():
            with TP2Client("http://x", "/search", REAL,
                           transport=httpx.MockTransport(lambda r: httpx.Response(200, json=SEARCH))) as c:
                c.recommend(secret, k=3)
    assert caplog.records and not any(secret in r.getMessage() for r in caplog.records)


# ---------------- observabilidade: versão dos serviços e violação de contrato ----------------
def _events(caplog):
    return [json.loads(r.message) for r in caplog.records if r.name == "tp3"]


def test_service_version_is_kept_and_logged(caplog):
    s = Settings(tp1_mode="repo", tp2_mode="search", retry_backoff_seconds=0.0, use_mock_services=True)
    with caplog.at_level(logging.INFO, logger="tp3"):
        with TP1Client("http://x", "/predict", s, transport=mock_tp1_transport(mode="repo")) as c1:
            cls = c1.predict("Encontre dois números que somam k")
        with TP2Client("http://x", "/search", s,
                       transport=httpx.MockTransport(lambda r: httpx.Response(200, json=SEARCH))) as c2:
            ret = c2.recommend("q", k=3)
    assert cls.service_version == "mock"          # TP1 repo: model_version
    assert ret.service_version == "1.0"           # TP2: embedding_contract_version
    ok = {e["service"]: e["version"] for e in _events(caplog) if e["event"] == "service_ok"}
    assert ok == {"TP1": "mock", "TP2": "1.0"}


def test_missing_version_is_none():
    with TP1Client("http://x", "/predict", Settings(retry_backoff_seconds=0.0),
                   transport=httpx.MockTransport(
                       lambda r: httpx.Response(200, json={"skills": ["Array"], "scores": {"Array": 0.9}}))) as c:
        assert c.predict("q").service_version is None


@pytest.mark.parametrize("body", [
    {"skills": "Array"},                                  # tipo inválido
    {"scores": {"Array": 0.9}},                           # campo obrigatório ausente
    {"skills": ["Array"], "scores": {"Array": 1.7}},      # score fora de 0..1
])
def test_contract_violation_is_logged_with_request_id(caplog, body):
    with TP1Client("http://x", "/predict", Settings(retry_backoff_seconds=0.0),
                   transport=httpx.MockTransport(lambda r: httpx.Response(200, json=body))) as c:
        with caplog.at_level(logging.INFO, logger="tp3"):
            with request_context("req-cv1"):
                with pytest.raises(ContractViolation):
                    c.predict("q")
    failed = [e for e in _events(caplog) if e["event"] == "service_failed"]
    assert len(failed) == 1
    assert failed[0]["request_id"] == "req-cv1" and failed[0]["service"] == "TP1"
    assert failed[0]["kind"] == "invalid_response" and failed[0]["status"] == 200


def test_tp2_contract_violation_is_logged(caplog):
    bad = {"results": [{"exercise_id": 1, "title_pt": "x"}]}   # sem similarity_score
    with TP2Client("http://x", "/search", REAL,
                   transport=httpx.MockTransport(lambda r: httpx.Response(200, json=bad))) as c:
        with caplog.at_level(logging.INFO, logger="tp3"):
            with pytest.raises(ContractViolation):
                c.recommend("q", k=3)
    assert any(e["event"] == "service_failed" and e["service"] == "TP2" and e["kind"] == "invalid_response"
               for e in _events(caplog))


def test_non_json_body_is_logged_and_not_retried(caplog):
    calls = {"n": 0}

    def handler(r):
        calls["n"] += 1
        return httpx.Response(200, text="<html>")
    with TP1Client("http://x", "/predict", Settings(retry_backoff_seconds=0.0),
                   transport=httpx.MockTransport(handler)) as c:
        with caplog.at_level(logging.INFO, logger="tp3"):
            with pytest.raises(ContractViolation):
                c.predict("q")
    assert calls["n"] == 1
    assert any(e["event"] == "service_failed" and e["kind"] == "invalid_response" for e in _events(caplog))
