"""Cliente do TP2 (Retrieval Híbrido): POST /skills/recommend."""
from __future__ import annotations

from typing import Any

from app.clients.base import BaseServiceClient
from app.errors import ContractViolation
from app.models import Evidence, RetrievalResult


class TP2Client(BaseServiceClient):
    service_name = "TP2"

    def recommend(self, query: str, k: int | None = None) -> RetrievalResult:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query não pode ser vazia")
        k = k if k is not None else self.settings.retrieval_k
        if k < 1:
            raise ValueError("k deve ser >= 1")
        data, latency = self._post_json({"query": query, "k": k})
        result = self.parse_response(data, latency)
        return RetrievalResult(results=result.results[:k], latency_ms=latency)

    @classmethod
    def parse_response(cls, data: dict[str, Any], latency_ms: float = 0.0) -> RetrievalResult:
        results = data.get("results")
        if not isinstance(results, list):
            raise ContractViolation(cls.service_name, "campo 'results' ausente ou não é list")
        evidences: list[Evidence] = []
        for i, item in enumerate(results):
            if not isinstance(item, dict):
                raise ContractViolation(cls.service_name, f"results[{i}] não é objeto")
            missing = [f for f in ("id", "title", "score") if f not in item]
            if missing:
                raise ContractViolation(cls.service_name, f"results[{i}] sem campos {missing}")
            score = item["score"]
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise ContractViolation(cls.service_name, f"results[{i}].score não numérico")
            topics = item.get("topics", [])
            if not isinstance(topics, list):
                raise ContractViolation(cls.service_name, f"results[{i}].topics não é list")
            evidences.append(Evidence(id=item["id"], title=str(item["title"]),
                                      score=float(score), topics=[str(t) for t in topics]))
        # garante ordem decrescente de score (E1 = melhor evidência)
        evidences.sort(key=lambda e: e.score, reverse=True)
        return RetrievalResult(results=evidences, latency_ms=latency_ms)
