"""Cliente do TP2 (Retrieval).

Dois modos (TP2_MODE):
  generic  POST /skills/recommend {"query","k"} -> {"results":[{id,title,score,topics}]}   (contrato do esqueleto)
  search   GET /search?q=&k= -> {"results":[{exercise_id,title_pt,similarity_score,skills,snippet,...}]}
           (endpoint real do TP2; é o único que devolve `snippet`, necessário para citar trecho)
"""
from __future__ import annotations

from typing import Any

from app.clients.base import BaseServiceClient
from app.errors import ContractViolation
from app.models import Evidence, RetrievalResult

# nomes de campo por modo
_FIELDS = {
    "generic": {"id": "id", "title": "title", "score": "score", "topics": "topics"},
    "search": {"id": "exercise_id", "title": "title_pt", "score": "similarity_score", "topics": "skills"},
}


class TP2Client(BaseServiceClient):
    service_name = "TP2"

    def recommend(self, query: str, k: int | None = None) -> RetrievalResult:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query não pode ser vazia")
        k = k if k is not None else self.settings.retrieval_k
        if not 1 <= k <= 20:
            raise ValueError("k deve estar entre 1 e 20")
        mode = self.settings.tp2_mode
        if mode == "search":
            data, latency = self._get_json({"q": query, "k": k})
        else:
            data, latency = self._post_json({"query": query, "k": k})
        result = self._finish(self.parse_response, data, latency, mode=mode)
        return self._with_ranks(result.results[:k], latency, result.service_version)

    @staticmethod
    def _with_ranks(evidences: list[Evidence], latency_ms: float,
                    version: str | None = None) -> RetrievalResult:
        ranked = [Evidence(e.id, e.title, e.score, e.topics, e.snippet, rank=i) for i, e in enumerate(evidences, 1)]
        return RetrievalResult(results=ranked, latency_ms=latency_ms, service_version=version)

    @classmethod
    def parse_response(cls, data: dict[str, Any], latency_ms: float = 0.0, mode: str = "generic") -> RetrievalResult:
        f = _FIELDS[mode]
        results = data.get("results")
        if not isinstance(results, list):
            raise ContractViolation(cls.service_name, "campo 'results' ausente ou não é list")
        evidences: list[Evidence] = []
        seen: set[str] = set()
        for i, item in enumerate(results):
            if not isinstance(item, dict):
                raise ContractViolation(cls.service_name, f"results[{i}] não é objeto")
            missing = [name for name in (f["id"], f["title"], f["score"]) if name not in item]
            if missing:
                raise ContractViolation(cls.service_name, f"results[{i}] sem campos {missing}")
            score = item[f["score"]]
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise ContractViolation(cls.service_name, f"results[{i}].{f['score']} não numérico")
            topics = item.get(f["topics"], [])
            if not isinstance(topics, list):
                raise ContractViolation(cls.service_name, f"results[{i}].{f['topics']} não é list")
            snippet = item.get("snippet", "")
            if not isinstance(snippet, str):
                raise ContractViolation(cls.service_name, f"results[{i}].snippet não é texto")
            key = str(item[f["id"]])
            if key in seen:  # evidência duplicada não pode ganhar dois marcadores [E#]
                continue
            seen.add(key)
            evidences.append(Evidence(id=item[f["id"]], title=str(item[f["title"]]), score=float(score),
                                      topics=[str(t) for t in topics], snippet=snippet))
        # garante ordem decrescente de score (E1 = melhor evidência); sort estável
        evidences.sort(key=lambda e: e.score, reverse=True)
        return cls._with_ranks(evidences, latency_ms)
