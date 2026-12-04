"""Modelos normalizados que o resto do TP3 consome (independentes do formato bruto)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Classification:
    skills: list[str]
    scores: dict[str, float]
    latency_ms: float = 0.0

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
    id: int | str
    title: str
    score: float
    topics: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RetrievalResult:
    results: list[Evidence]
    latency_ms: float = 0.0

    @property
    def top_score(self) -> float:
        return max((e.score for e in self.results), default=0.0)
