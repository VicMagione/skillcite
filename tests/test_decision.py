#Testes da política de abstenção (Sem rede)
import pytest

from app.config import Settings
from app.decision.policy import Decision, decide
from app.evidence.answer import DraftAnswer
from app.evidence.citations import verify_citations
from app.evidence.hybrid import EvidenceItem, EvidenceSet
from app.evidence.params import EvidenceParams
from app.errors import ServiceTimeout, ServiceUnavailable
from app.models import Classification, Evidence, RetrievalResult

S = Settings(use_mock_services=True, retry_backoff_seconds=0.0)
P = EvidenceParams()


def _es(query="q", skills=None, evidences=None, errors=None):
    cls = Classification(skills=skills or [], scores={s: 0.9 for s in (skills or [])}) if skills is not None else None
    ret = RetrievalResult(evidences or []) if evidences is not None else None
    es = EvidenceSet(request_id="r-test", query=query, params=P,
                     classification=cls, retrieval=ret, errors=list(errors or []))
    for i, e in enumerate(evidences or [], 1):
        es.items.append(EvidenceItem(
            marker=f"E{i}", source_id=str(e.id), title=e.title,
            snippet=e.snippet or e.title, snippet_source="snippet",
            similarity=e.score, skill_coverage=0.0, hybrid_score=e.score,
            tp2_rank=i, topics=tuple(e.topics),
        ))
    # status() deriva de retrieval.results/items; para cenários "forçados" usamos monkeypatch
    return es


def _draft(text="ok [E1]", grounded=True):
    # DraftAnswer.grounded é @property; para forçar um draft "não fundamentado",
    # usamos text="" e origin="sem_evidencia"
    if not grounded:
        return DraftAnswer(text="", report=None, origin="sem_evidencia")
    es = _es(evidences=[Evidence(id=1, title="X", score=0.9, topics=[], snippet="s", rank=1)])
    report = verify_citations(text, es)
    return DraftAnswer(text=text, report=report, origin="template")


def test_responder_quando_fundamentada():
    ev = [Evidence(id=1, title="Two Sum", score=0.9, topics=["Two Pointers"], snippet="dois ponteiros", rank=1)]
    es = _es(skills=["Two Pointers"], evidences=ev)
    d = _draft("Use dois ponteiros [E1].")
    r = decide(es, d, S)
    assert r.decision == Decision.RESPONDER, r.reasons


def test_abster_quando_tp2_indisponivel():
    es = _es(evidences=None, errors=[ServiceTimeout("TP2", "timeout")])
    assert es.status() == "RECUPERACAO_INDISPONIVEL"
    r = decide(es, None, S)
    assert r.decision == Decision.ABSTER


def test_abster_fora_do_dominio():
    es = _es(evidences=[], skills=[])
    assert es.status() == "SEM_CANDIDATOS"
    r = decide(es, None, S)
    assert r.decision == Decision.ABSTER and "nenhum exercício" in r.justification


def test_pedir_esclarecimento_quando_ambiguo():
    # retrieval tem resultados, mas nenhum passou o limiar -> items vazio
    ev = [Evidence(id=1, title="X", score=0.42, topics=[], snippet="s", rank=1)]
    es = _es(evidences=ev)          # status() == SEM_EVIDENCIA_SUFICIENTE (results>0, items=0)
    # mas _es popula items; forçamos o cenário real:
    es.items.clear()
    assert es.status() == "SEM_EVIDENCIA_SUFICIENTE"
    r = decide(es, None, S)
    assert r.decision == Decision.PEDIR_ESCLARECIMENTO


def test_abster_quando_tp1_falha_mas_ha_evidencia():
    ev = [Evidence(id=1, title="X", score=0.9, topics=[], snippet="s", rank=1)]
    es = _es(evidences=ev)
    es.classification = None
    es.errors = [ServiceTimeout("TP1", "timeout")]
    assert es.status() == "COM_EVIDENCIA"
    d = _draft()
    r = decide(es, d, S)
    assert r.decision == Decision.ABSTER and "classificador" in r.justification


def test_abster_quando_draft_nao_fundamentado():
    ev = [Evidence(id=1, title="X", score=0.9, topics=[], snippet="s", rank=1)]
    es = _es(skills=["A"], evidences=ev)
    r = decide(es, _draft(grounded=False), S)
    assert r.decision == Decision.ABSTER and "não consegui" in r.justification.lower()


def test_abster_quando_draft_cita_desconhecido():
    ev = [Evidence(id=1, title="X", score=0.9, topics=[], snippet="s", rank=1)]
    es = _es(skills=["A"], evidences=ev)
    # forçamos um draft "grounded" que na verdade cita E9 (defesa em profundidade)
    bad = _draft("cita [E9] inexistente")
    # verify_citations já rejeita -> grounded=False; a regra 5 pega
    assert not bad.grounded
    r = decide(es, bad, S)
    assert r.decision == Decision.ABSTER