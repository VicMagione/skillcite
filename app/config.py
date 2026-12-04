"""Configuração externa do TP3 (lida de variáveis de ambiente / arquivo .env).

Nenhuma URL, timeout ou limiar fica hardcoded no código: tudo vem daqui.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

TRUE_VALUES = {"1", "true", "yes", "y", "on", "sim"}


def load_dotenv(path: str | Path = ".env", override: bool = False) -> dict[str, str]:
    """Leitor mínimo de .env (sem dependência extra). Ignora comentários e linhas vazias."""
    p = Path(path)
    loaded: dict[str, str] = {}
    if not p.is_file():
        return loaded
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        loaded[key] = value
        if override or key not in os.environ:
            os.environ[key] = value
    return loaded


def _as_bool(value: str | None, default: bool = False) -> bool:
    return default if value is None else value.strip().lower() in TRUE_VALUES


def _as_float(env: Mapping[str, str], key: str, default: float) -> float:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Variável {key}={raw!r} deve ser numérica") from exc


def _as_int(env: Mapping[str, str], key: str, default: int) -> int:
    return int(_as_float(env, key, default))


@dataclass(frozen=True)
class Settings:
    tp1_url: str = "http://localhost:8001"
    tp2_url: str = "http://localhost:8002"
    tp1_path: str = "/predict"
    tp2_path: str = "/skills/recommend"
    timeout_seconds: float = 5.0
    max_retries: int = 1  # tentativas extras (apenas timeout / conexão / 5xx)
    retry_backoff_seconds: float = 0.2
    use_mock_services: bool = False
    simulate_fault: Optional[str] = None  # ex.: TP1_TIMEOUT, TP2_UNAVAILABLE (só com mocks)
    min_confidence_threshold: float = 0.60
    min_margin_threshold: float = 0.15
    retrieval_k: int = 5
    llm_provider: str = "deterministic"
    llm_model: str = "llama3.2"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if env is None else env
        fault = (env.get("SIMULATE_FAULT") or "").strip() or None
        s = cls(
            tp1_url=env.get("TP1_SERVICE_URL", cls.tp1_url).rstrip("/"),
            tp2_url=env.get("TP2_SERVICE_URL", cls.tp2_url).rstrip("/"),
            tp1_path=env.get("TP1_PATH", cls.tp1_path),
            tp2_path=env.get("TP2_PATH", cls.tp2_path),
            timeout_seconds=_as_float(env, "TIMEOUT_SECONDS", cls.timeout_seconds),
            max_retries=_as_int(env, "MAX_RETRIES", cls.max_retries),
            retry_backoff_seconds=_as_float(env, "RETRY_BACKOFF_SECONDS", cls.retry_backoff_seconds),
            use_mock_services=_as_bool(env.get("USE_MOCK_SERVICES")),
            simulate_fault=fault,
            min_confidence_threshold=_as_float(env, "MIN_CONFIDENCE_THRESHOLD", cls.min_confidence_threshold),
            min_margin_threshold=_as_float(env, "MIN_MARGIN_THRESHOLD", cls.min_margin_threshold),
            retrieval_k=_as_int(env, "RETRIEVAL_K", cls.retrieval_k),
            llm_provider=env.get("LLM_PROVIDER", cls.llm_provider).strip().lower(),
            llm_model=env.get("LLM_MODEL", cls.llm_model),
        )
        s.validate()
        return s

    def validate(self) -> None:
        if self.timeout_seconds <= 0:
            raise ValueError("TIMEOUT_SECONDS deve ser > 0")
        if self.max_retries < 0:
            raise ValueError("MAX_RETRIES deve ser >= 0")
        for name in ("min_confidence_threshold", "min_margin_threshold"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                raise ValueError(f"{name.upper()} deve estar entre 0 e 1")
        if self.retrieval_k < 1:
            raise ValueError("RETRIEVAL_K deve ser >= 1")


def get_settings(dotenv_path: str | Path = ".env") -> Settings:
    """Carrega .env (se existir) e devolve Settings validado."""
    load_dotenv(dotenv_path)
    return Settings.from_env()
