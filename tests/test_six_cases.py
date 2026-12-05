"""Os mocks + clientes reproduzem o comportamento-base dos 6 casos de evaluation/six-cases.yaml.
(A decisão final RESPONDER/ABSTER/PEDIR_ESCLARECIMENTO é da Pessoa C; aqui validamos os INSUMOS.)"""
from pathlib import Path

import pytest
import yaml

from app.config import Settings
from app.errors import ServiceError
from tests.conftest import make_clients

ROOT = Path(__file__).resolve().parents[1]   # independe do diretório de onde o pytest é chamado
CASES = yaml.safe_load((ROOT / "evaluation" / "six-cases.yaml").read_text(encoding="utf-8"))["cases"]
S = Settings(use_mock_services=True, retry_backoff_seconds=0.0)


def test_yaml_has_six_cases():
    assert [c["id"] for c in CASES] == [1, 2, 3, 4, 5, 6]


@pytest.mark.parametrize("case", [c for c in CASES if c["expected_decision"] == "RESPONDER"], ids=lambda c: f"caso{c['id']}")
def test_answerable_cases_have_confident_signals(case):
    tp1, tp2 = make_clients(S)
    cls, ev = tp1.predict(case["input_text"]), tp2.recommend(case["input_text"])
    assert cls.top_score >= S.min_confidence_threshold
    assert set(cls.skills) & set(case["expected_skills"]), "skills previstas devem se sobrepor às esperadas"
    assert len(ev.results) >= 1 and ev.top_score >= S.min_confidence_threshold


def test_caso1_has_at_least_two_citable_evidences():
    tp1, tp2 = make_clients(S)
    assert len(tp2.recommend(CASES[0]["input_text"]).results) >= 2  # [E1], [E2]


def test_caso4_ambiguous_has_low_confidence_and_small_margin():
    tp1, tp2 = make_clients(S)
    cls = tp1.predict(CASES[3]["input_text"])
    assert cls.top_score < S.min_confidence_threshold or cls.margin < S.min_margin_threshold


def test_caso5_ood_has_no_support():
    tp1, tp2 = make_clients(S)
    assert tp1.predict(CASES[4]["input_text"]).skills == []
    assert tp2.recommend(CASES[4]["input_text"]).results == []


def test_caso6_fault_is_graceful():
    case = CASES[5]
    tp1, _ = make_clients(S, case["simulate_fault"])
    with pytest.raises(ServiceError) as ei:
        tp1.predict(case["input_text"])
    assert ei.value.kind == "timeout" and ei.value.user_message()
