"""Cliente do TP1 (Classificador de Skills).

Três modos (TP1_MODE):
  standalone  POST /predict {"text"} -> {"skills": [str], "scores"|"confidence": {...}}        (contrato do esqueleto)
  repo        POST /predict {"enunciado"} -> {"skills": [{"skill","confidence"}], "model_version", "input_length"}
              (API do repositório do TP1: api/main.py + api/schemas.py)
  embedded    POST /skills/recommend {"query","top_n"} no serviço do TP2; usa methods.supervised_tp1
              (modelo do TP1 retreinado, rodando dentro do serviço do TP2)
"""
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
        mode = self.settings.tp1_mode
        if mode == "embedded":
            data, latency = self._post_json({"query": text, "top_n": self.settings.top_n})
            return self._finish(self.parse_embedded_response, data, latency)
        if mode == "repo":
            data, latency = self._post_json({"enunciado": text})
            return self._finish(self.parse_repo_response, data, latency)
        data, latency = self._post_json({"text": text})
        return self._finish(self.parse_response, data, latency)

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

    @classmethod
    def parse_repo_response(cls, data: dict[str, Any], latency_ms: float = 0.0) -> Classification:
        """API do TP1: skills = [{"skill": str, "confidence": 0..1}], todas já acima do limiar do modelo."""
        raw = data.get("skills")
        if not isinstance(raw, list):
            raise ContractViolation(cls.service_name, "campo 'skills' ausente ou não é list")
        skills: list[str] = []
        scores: dict[str, float] = {}
        for i, item in enumerate(raw):
            if not isinstance(item, dict):
                raise ContractViolation(cls.service_name, f"skills[{i}] não é objeto {{skill, confidence}}")
            name, conf = item.get("skill"), item.get("confidence")
            if not isinstance(name, str) or not name:
                raise ContractViolation(cls.service_name, f"skills[{i}].skill ausente ou inválido")
            if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not 0.0 <= float(conf) <= 1.0:
                raise ContractViolation(cls.service_name, f"confidence de {name!r} inválida: {conf!r} (esperado 0..1)")
            if name in scores:
                continue  # duplicata: mantém a primeira
            skills.append(name)
            scores[name] = float(conf)
        return Classification(skills=skills, scores=scores, latency_ms=latency_ms)

    @classmethod
    def parse_embedded_response(cls, data: dict[str, Any], latency_ms: float = 0.0) -> Classification:
        """methods.supervised_tp1.skills = [{name, score, above_threshold}] -> Classification.

        `skills` = as com above_threshold=True (previstas pelo serviço, limiar ajustado na validação);
        `scores` = todas as listadas (para top_score/margin)."""
        methods = data.get("methods")
        sup = methods.get("supervised_tp1") if isinstance(methods, dict) else None
        raw = sup.get("skills") if isinstance(sup, dict) else None
        if not isinstance(raw, list):
            raise ContractViolation(cls.service_name, "campo 'methods.supervised_tp1.skills' ausente ou não é list")
        skills: list[str] = []
        scores: dict[str, float] = {}
        for i, item in enumerate(raw):
            if not isinstance(item, dict):
                raise ContractViolation(cls.service_name, f"supervised_tp1.skills[{i}] não é objeto")
            name, score, above = item.get("name"), item.get("score"), item.get("above_threshold")
            if not isinstance(name, str) or not name:
                raise ContractViolation(cls.service_name, f"supervised_tp1.skills[{i}].name ausente ou inválido")
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0.0 <= float(score) <= 1.0:
                raise ContractViolation(cls.service_name, f"score de {name!r} inválido: {score!r} (esperado 0..1)")
            if not isinstance(above, bool):
                raise ContractViolation(cls.service_name, f"supervised_tp1.skills[{i}].above_threshold não é booleano")
            if name in scores:
                continue  # duplicata: mantém a primeira
            scores[name] = float(score)
            if above:
                skills.append(name)
        return Classification(skills=skills, scores=scores, latency_ms=latency_ms)
