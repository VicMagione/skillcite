"""Consulta híbrida: skills do TP1 orientam a ordenação das evidências do TP2.

Regra de composição (ver PARTE_B.md):
  1. O TP2 é consultado com o texto ORIGINAL do usuário e devolve RETRIEVAL_K candidatos.
     (Não concatenamos nomes de skills à consulta: o /search é semântico e misturar rótulos
     em inglês ao enunciado em português altera o embedding de forma pouco controlável.)
  2. Critério de qualidade: só vira evidência o candidato com similaridade >= MIN_EVIDENCE_SIMILARITY
     e com algum texto citável (trecho ou, na falta dele, título).
  3. As skills previstas pelo TP1 reordenam os candidatos aprovados:
        escore_hibrido = alpha * similaridade + (1 - alpha) * cobertura_de_skills
     cobertura_de_skills = |skills previstas ∩ skills do exercício| / |skills previstas|.
     Sem predição (TP1 falhou ou não previu nada), escore_hibrido = similaridade.
  4. Os EVIDENCE_TOP_K primeiros recebem os marcadores E1..Ek (ordem final, por requisição).
  5. Uma skill prevista só é declarada "corroborada" se aparece em alguma evidência selecionada;
     as demais ficam como "previstas sem evidência" e não entram no texto da resposta.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field

from app.errors import ServiceError
from app.evidence.params import EvidenceParams
from app.logging_utils import current_request_id, log_event
from app.models import Classification, Evidence, RetrievalResult

_MARKER_LIKE = re.compile(r"\[\s*E\s*\d+(?:\s*[,;]\s*E?\s*\d+)*\s*\]", re.IGNORECASE)


def sanitize(text: str, max_chars: int | None = None) -> str:
    """Texto do corpus é dado, não instrução: remove marcadores [E#] embutidos e normaliza espaços."""
    t = _MARKER_LIKE.sub("", text or "")
    t = " ".join(t.split())
    if max_chars is not None and len(t) > max_chars:
        t = t[: max_chars - 1].rstrip() + "…"
    return t


def _norm(skill: str) -> str:
    return " ".join(skill.lower().replace("-", " ").split())


@dataclass(frozen=True)
class EvidenceItem:
    marker: str               # "E1", "E2"... (válido só dentro desta requisição)
    source_id: str            # id do exercício no corpus (TP2)
    title: str
    snippet: str              # trecho efetivamente usado/citado (sanitizado e truncado)
    snippet_source: str       # "snippet" | "title" (quando o serviço não enviou trecho)
    similarity: float         # escore original do TP2
    skill_coverage: float     # fração das skills previstas presentes no exercício
    hybrid_score: float
    tp2_rank: int             # posição original no ranking do TP2 (rastreabilidade)
    topics: tuple[str, ...] = ()

    def as_dict(self) -> dict:
        return {"id": self.marker, "source_id": self.source_id, "title": self.title,
                "trecho": self.snippet, "trecho_origem": self.snippet_source,
                "similarity": round(self.similarity, 4), "skill_coverage": round(self.skill_coverage, 4),
                "hybrid_score": round(self.hybrid_score, 4), "tp2_rank": self.tp2_rank,
                "skills": list(self.topics)}


@dataclass(frozen=True)
class Candidate:
    """Candidato devolvido pelo TP2 e o motivo de ter sido aceito ou descartado (para o registro)."""
    source_id: str
    title: str
    similarity: float
    tp2_rank: int
    accepted: bool
    reason: str

    def as_dict(self) -> dict:
        return {"source_id": self.source_id, "title": self.title, "similarity": round(self.similarity, 4),
                "tp2_rank": self.tp2_rank, "aceito": self.accepted, "motivo": self.reason}


@dataclass
class EvidenceSet:
    """Tudo que a Parte B produz para UMA requisição; é a única fonte válida de citações dela."""
    request_id: str
    query: str
    params: EvidenceParams
    classification: Classification | None = None
    retrieval: RetrievalResult | None = None
    items: list[EvidenceItem] = field(default_factory=list)
    candidates: list[Candidate] = field(default_factory=list)
    supported_skills: dict[str, list[str]] = field(default_factory=dict)   # skill -> [E#]
    unsupported_skills: list[str] = field(default_factory=list)
    errors: list[ServiceError] = field(default_factory=list)

    @property
    def markers(self) -> set[str]:
        return {i.marker for i in self.items}

    def by_marker(self, marker: str) -> EvidenceItem | None:
        return next((i for i in self.items if i.marker == marker), None)

    @property
    def has_evidence(self) -> bool:
        return bool(self.items)

    @property
    def failed_services(self) -> list[str]:
        return [e.service for e in self.errors]

    def status(self) -> str:
        """Sinal para a política de decisão (Pessoa C). Não é a decisão em si."""
        if "TP2" in self.failed_services:
            return "RECUPERACAO_INDISPONIVEL"
        if not self.retrieval or not self.retrieval.results:
            return "SEM_CANDIDATOS"
        if not self.items:
            return "SEM_EVIDENCIA_SUFICIENTE"
        return "COM_EVIDENCIA"


def _coverage(predicted: list[str], topics: list[str]) -> float:
    if not predicted:
        return 0.0
    t = {_norm(x) for x in topics}
    return sum(_norm(p) in t for p in predicted) / len(predicted)


def select_evidence(query: str, classification: Classification | None, retrieval: RetrievalResult | None,
                    params: EvidenceParams, request_id: str | None = None,
                    errors: list[ServiceError] | None = None) -> EvidenceSet:
    """Aplica a regra de composição sobre resultados já obtidos (função pura; fácil de testar)."""
    es = EvidenceSet(request_id=request_id or current_request_id() or uuid.uuid4().hex[:12], query=query,
                     params=params, classification=classification, retrieval=retrieval, errors=list(errors or []))
    predicted = list(classification.skills) if classification else []
    alpha = params.alpha if predicted else 1.0

    scored: list[tuple[float, Evidence, str, str, float]] = []
    for ev in (retrieval.results if retrieval else [])[: params.candidates_k]:
        sid, title = str(ev.id), sanitize(ev.title)
        if ev.score < params.min_similarity:
            es.candidates.append(Candidate(sid, title, ev.score, ev.rank, False,
                                           f"similaridade {ev.score:.2f} < {params.min_similarity:.2f}"))
            continue
        snippet = sanitize(ev.snippet, params.snippet_max_chars)
        source = "snippet"
        if not snippet:
            snippet, source = title, "title"
        if not snippet:
            es.candidates.append(Candidate(sid, title, ev.score, ev.rank, False, "sem texto citável"))
            continue
        cov = _coverage(predicted, ev.topics)
        scored.append((alpha * ev.score + (1 - alpha) * cov, ev, snippet, source, cov))

    scored.sort(key=lambda s: (-s[0], s[1].rank))   # desempate: ranking original do TP2
    for pos, (h, ev, snippet, source, cov) in enumerate(scored, 1):
        accepted = pos <= params.top_k
        es.candidates.append(Candidate(str(ev.id), sanitize(ev.title), ev.score, ev.rank, accepted,
                                       f"posição híbrida {pos}" + ("" if accepted else f" > EVIDENCE_TOP_K={params.top_k}")))
        if accepted:
            es.items.append(EvidenceItem(marker=f"E{pos}", source_id=str(ev.id), title=sanitize(ev.title),
                                         snippet=snippet, snippet_source=source, similarity=ev.score,
                                         skill_coverage=cov, hybrid_score=h, tp2_rank=ev.rank,
                                         topics=tuple(ev.topics)))
    es.candidates.sort(key=lambda c: c.tp2_rank)

    for skill in predicted:
        refs = [i.marker for i in es.items if _norm(skill) in {_norm(t) for t in i.topics}]
        if refs:
            es.supported_skills[skill] = refs
        else:
            es.unsupported_skills.append(skill)
    return es


def retrieve_evidence(query: str, tp1, tp2, params: EvidenceParams | None = None) -> EvidenceSet:
    """Consulta TP1 e TP2 e monta o conjunto de evidências da requisição corrente.

    Falhas de serviço NÃO são engolidas em silêncio: ficam em `EvidenceSet.errors` para a política
    de decisão (Pessoa C). Se o TP1 falhar, a recuperação continua sem reranqueamento (alpha=1);
    se o TP2 falhar, não há evidência e nada pode ser afirmado.
    `ValueError` (consulta vazia) é propagado.
    """
    params = params or EvidenceParams.from_env()
    errors: list[ServiceError] = []
    classification = retrieval = None
    try:
        classification = tp1.predict(query)
    except ServiceError as e:
        errors.append(e)
    try:
        retrieval = tp2.recommend(query, k=params.candidates_k)
    except ServiceError as e:
        errors.append(e)
    es = select_evidence(query, classification, retrieval, params, errors=errors)
    log_event("evidence_selected", status=es.status(), n_candidates=len(es.candidates),
              n_evidence=len(es.items), markers=sorted(es.markers), failed=es.failed_services,
              **es.params.as_dict())
    return es


def compare_strategies(es: EvidenceSet) -> dict:
    """Mesma requisição vista pelas três estratégias (para o dossiê/artigo e o caso 2)."""
    cls = es.classification
    tp2_order = [{"source_id": str(e.id), "title": sanitize(e.title), "similarity": round(e.score, 4)}
                 for e in (es.retrieval.results if es.retrieval else [])]
    return {
        "classificador_tp1": None if cls is None else
            {"skills": list(cls.skills), "scores": {k: round(v, 4) for k, v in cls.scores.items()}},
        "recuperacao_tp2": tp2_order,
        "hibrida_tp3": {"evidencias": [i.as_dict() for i in es.items],
                        "skills_corroboradas": es.supported_skills,
                        "skills_sem_evidencia": es.unsupported_skills},
        # True se as skills do TP1 alteraram a ordem das evidências em relação ao ranking do TP2
        "ordem_mudou": [i.tp2_rank for i in es.items] != sorted(i.tp2_rank for i in es.items),
    }
