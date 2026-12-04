"""Testes de contrato TP1/TP2: validam o PARSER dos clientes contra payloads válidos e inválidos."""
import pytest

from app.clients import TP1Client, TP2Client
from app.errors import ContractViolation


# ---------------- TP1 ----------------
def test_tp1_contract_scores_key():
    c = TP1Client.parse_response({"skills": ["Array", "Hash Table"], "scores": {"Array": 0.94, "Hash Table": 0.88}})
    assert c.skills == ["Array", "Hash Table"]
    assert c.top_score == 0.94 and c.margin == pytest.approx(0.06)


def test_tp1_contract_confidence_key_from_readme():
    # README usa "confidence"; contratos_tp1_tp2.md usa "scores": o cliente aceita ambos.
    c = TP1Client.parse_response({"skills": ["Array"], "confidence": {"Array": 0.9}})
    assert c.scores == {"Array": 0.9}


def test_tp1_empty_prediction_is_valid():
    c = TP1Client.parse_response({"skills": [], "scores": {}})
    assert c.skills == [] and c.top_score == 0.0 and c.margin == 0.0


@pytest.mark.parametrize("bad", [
    {}, {"skills": "Array"}, {"skills": [1, 2]},
    {"skills": ["A"], "scores": [0.9]},
    {"skills": ["A"], "scores": {"A": 1.7}},
    {"skills": ["A"], "scores": {"A": "alto"}},
    {"skills": ["A"], "scores": {"A": True}},
])
def test_tp1_contract_violations(bad):
    with pytest.raises(ContractViolation):
        TP1Client.parse_response(bad)


# ---------------- TP2 ----------------
def test_tp2_contract_ok_and_sorted():
    r = TP2Client.parse_response({"results": [
        {"id": 2, "title": "B", "score": 0.5, "topics": ["Array"]},
        {"id": 1, "title": "Two Sum", "score": 0.89, "topics": ["Array", "Hash Table"]},
    ]})
    assert [e.id for e in r.results] == [1, 2]  # E1 = melhor score
    assert r.top_score == 0.89


def test_tp2_empty_results_is_valid():
    assert TP2Client.parse_response({"results": []}).results == []


def test_tp2_topics_optional():
    assert TP2Client.parse_response({"results": [{"id": 1, "title": "X", "score": 0.1}]}).results[0].topics == []


@pytest.mark.parametrize("bad", [
    {}, {"results": "x"}, {"results": [1]},
    {"results": [{"id": 1, "title": "X"}]},
    {"results": [{"id": 1, "title": "X", "score": "0.9"}]},
    {"results": [{"id": 1, "title": "X", "score": 0.9, "topics": "Array"}]},
])
def test_tp2_contract_violations(bad):
    with pytest.raises(ContractViolation):
        TP2Client.parse_response(bad)


# ---------------- Política de abstenção (limiar vem do .env, não hardcoded) ----------------
def test_threshold_from_settings(settings):
    conf = 0.10
    decision = "ABSTER" if conf < settings.min_confidence_threshold else "RESPONDER"
    assert decision == "ABSTER"
