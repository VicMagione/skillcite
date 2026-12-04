"""Cliente do TP1 (Classificador de Skills): POST /predict."""
from __future__ import annotations

from typing import Any

from app.clients.base import BaseServiceClient
from app.errors import ContractViolation
from app.models import Classification


class TP1Client(BaseServiceClient):
    service_name = "TP1"

    def predict(self, text: str) -> Classification:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text não pode ser vazio")
        data, latency = self._post_json({"text": text})
        return self.parse_response(data, latency)

    @classmethod
    def parse_response(cls, data: dict[str, Any], latency_ms: float = 0.0) -> Classification:
        """Valida o contrato. Aceita `scores` (contratos_tp1_tp2.md) ou `confidence` (README)."""
        skills = data.get("skills")
        if not isinstance(skills, list) or not all(isinstance(s, str) for s in skills):
            raise ContractViolation(cls.service_name, "campo 'skills' ausente ou não é list[str]")
        raw_scores = data.get("scores", data.get("confidence"))
        if raw_scores is None:
            raw_scores = {}
        if not isinstance(raw_scores, dict):
            raise ContractViolation(cls.service_name, "campo 'scores'/'confidence' não é dict")
        scores: dict[str, float] = {}
        for k, v in raw_scores.items():
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.0 <= float(v) <= 1.0:
                raise ContractViolation(cls.service_name, f"score de {k!r} inválido: {v!r} (esperado 0..1)")
            scores[str(k)] = float(v)
        return Classification(skills=list(skills), scores=scores, latency_ms=latency_ms)
