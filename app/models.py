"""Modelos normalizados que o resto do TP3 consome (independentes do formato bruto)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Classification:
    skills: list[str]
    scores: dict[str, float]
    latency_ms: float = 0.0
    service_version: str | None = None   # versão informada pelo serviço (ex.: model_version); None se ausente

    @property
    def top_score(self) -> float:
        return max(self.scores.values(), default=0.0)

    @property
    def margin(self) -> float:
        """Diferença entre o 1º e o 2º maior score (usada na política de abstenção)."""
        vals = sorted(self.scores.values(), reverse=True)
        if not vals:
            return 0.0
        return vals[0] - (vals[1] if len(vals) > 1 else 0.0)


@dataclass(frozen=True)
class Evidence:
    id: int | str                  # id do exercício no corpus (TP2)
    title: str
    score: float
    topics: list[str] = field(default_factory=list)
    snippet: str = ""              # trecho recuperado; "" se o serviço não enviou (modo generic)
    rank: int = 0                  # 1-based, preenchido por RetrievalResult/clientes

    @property
    def ref(self) -> str:
        """Marcador de citação ([E1], [E2]...) = posição no ranking."""
        return f"E{self.rank}"

    def as_reference(self) -> dict:
        """Forma do 'Contrato de referência do integrador' do dossiê (id = marcador, source_id = exercício)."""
        return {"id": self.ref, "title": self.title, "snippet": self.snippet, "rank": self.rank,
                "source_id": str(self.id), "score": self.score, "topics": list(self.topics)}


@dataclass(frozen=True)
class RetrievalResult:
    results: list[Evidence]
    latency_ms: float = 0.0
    service_version: str | None = None   # versão informada pelo serviço (ex.: embedding_contract_version)

    @property
    def top_score(self) -> float:
        return max((e.score for e in self.results), default=0.0)

    def as_reference(self) -> list[dict]:
        return [e.as_reference() for e in self.results]
