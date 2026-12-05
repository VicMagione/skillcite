"""Parâmetros da Parte B (recuperação e evidência), lidos do ambiente/.env.

Ficam fora de `app/config.py` (Parte A) para não alterar o contrato dos clientes.

| Variável                 | Padrão | Papel |
|--------------------------|--------|-------|
| RETRIEVAL_K (Parte A)    | 5      | candidatos pedidos ao TP2 antes do reranqueamento híbrido |
| EVIDENCE_TOP_K           | 3      | máximo de evidências exibidas/citáveis (E1..Ek) |
| MIN_EVIDENCE_SIMILARITY  | 0.50   | critério de qualidade: similaridade mínima do TP2 para virar evidência |
| HYBRID_ALPHA             | 0.70   | peso da similaridade no escore híbrido (1 - alpha = peso das skills do TP1) |
| SNIPPET_MAX_CHARS        | 240    | tamanho máximo do trecho exibido/citado |

A justificativa de cada valor está em PARTE_B.md (seção "Parâmetros").
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


def _num(env: Mapping[str, str], key: str, default, cast):
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        return cast(raw)
    except ValueError as exc:
        raise ValueError(f"Variável {key}={raw!r} inválida") from exc


@dataclass(frozen=True)
class EvidenceParams:
    candidates_k: int = 5
    top_k: int = 3
    min_similarity: float = 0.50
    alpha: float = 0.70
    snippet_max_chars: int = 240

    def validate(self) -> "EvidenceParams":
        if not 1 <= self.candidates_k <= 20:
            raise ValueError("RETRIEVAL_K deve estar entre 1 e 20")
        if not 1 <= self.top_k <= self.candidates_k:
            raise ValueError("EVIDENCE_TOP_K deve estar entre 1 e RETRIEVAL_K")
        if not 0.0 <= self.min_similarity <= 1.0:
            raise ValueError("MIN_EVIDENCE_SIMILARITY deve estar entre 0 e 1")
        if not 0.0 <= self.alpha <= 1.0:
            raise ValueError("HYBRID_ALPHA deve estar entre 0 e 1")
        if self.snippet_max_chars < 20:
            raise ValueError("SNIPPET_MAX_CHARS deve ser >= 20")
        return self

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "EvidenceParams":
        env = os.environ if env is None else env
        return cls(
            candidates_k=_num(env, "RETRIEVAL_K", cls.candidates_k, int),
            top_k=_num(env, "EVIDENCE_TOP_K", cls.top_k, int),
            min_similarity=_num(env, "MIN_EVIDENCE_SIMILARITY", cls.min_similarity, float),
            alpha=_num(env, "HYBRID_ALPHA", cls.alpha, float),
            snippet_max_chars=_num(env, "SNIPPET_MAX_CHARS", cls.snippet_max_chars, int),
        ).validate()

    def as_dict(self) -> dict:
        return {"retrieval_k": self.candidates_k, "evidence_top_k": self.top_k,
                "min_evidence_similarity": self.min_similarity, "hybrid_alpha": self.alpha,
                "snippet_max_chars": self.snippet_max_chars}
