"""Configuração externa do TP3 (lida de variáveis de ambiente / arquivo .env).

Nenhuma URL, timeout ou limiar fica hardcoded no código: tudo vem daqui.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

TRUE_VALUES = {"1", "true", "yes", "y", "on", "sim"}
FALSE_VALUES = {"0", "false", "no", "n", "off", "nao", "não", ""}
TP1_MODES = ("standalone", "repo", "embedded")   # standalone: esqueleto {"text"} | repo: API do repo TP1 {"enunciado"} | embedded: methods.supervised_tp1 do TP2
TP2_MODES = ("generic", "search")        # generic: POST {"query","k"} -> results | search: GET /search?q&k
LLM_PROVIDERS = ("deterministic", "ollama", "gemini", "groq")
DEFAULT_PATHS = {"tp1": {"standalone": "/predict", "repo": "/predict", "embedded": "/skills/recommend"},
                 "tp2": {"generic": "/skills/recommend", "search": "/search"}}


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
        key, value = key.strip().removeprefix("export ").strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]                        # aspas: o conteúdo é literal
        else:
            value = value.split(" #", 1)[0].strip()    # comentário inline só fora de aspas
        loaded[key] = value
        if override or key not in os.environ:
            os.environ[key] = value
    return loaded


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    v = value.strip().lower()
    if v not in TRUE_VALUES | FALSE_VALUES:
        raise ValueError(f"valor booleano inválido: {value!r} (use true/false)")
    return v in TRUE_VALUES


def _as_float(env: Mapping[str, str], key: str, default: float) -> float:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Variável {key}={raw!r} deve ser numérica") from exc


def _as_int(env: Mapping[str, str], key: str, default: int) -> int:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)          # estrito: "1.9" não vira 1 em silêncio
    except ValueError as exc:
        raise ValueError(f"Variável {key}={raw!r} deve ser um inteiro") from exc


def _as_choice(env: Mapping[str, str], key: str, default: str, options: tuple[str, ...]) -> str:
    v = (env.get(key) or default).strip().lower() or default
    if v not in options:
        raise ValueError(f"Variável {key}={v!r} inválida; use uma de: {', '.join(options)}")
    return v


@dataclass(frozen=True)
class Settings:
    tp1_url: str = "http://localhost:8001"
    tp2_url: str = "http://localhost:8002"
    tp1_mode: str = "standalone"
    tp2_mode: str = "generic"
    tp1_path: Optional[str] = None  # None = padrão do modo (ver DEFAULT_PATHS)
    tp2_path: Optional[str] = None
    timeout_seconds: float = 5.0
    max_retries: int = 1  # tentativas extras (apenas timeout / conexão / 5xx)
    retry_backoff_seconds: float = 0.2
    use_mock_services: bool = False
    simulate_fault: Optional[str] = None  # ex.: TP1_TIMEOUT, TP2_UNAVAILABLE (só com mocks)
    min_confidence_threshold: float = 0.60
    min_margin_threshold: float = 0.15
    retrieval_k: int = 5
    top_n: int = 5  # nº máx. de skills pedidas ao TP1 no modo embedded
    llm_provider: str = "deterministic"
    llm_model: str = "llama3.2"

    def __post_init__(self):
        # frozen=True: resolve o caminho padrão do modo escolhido sem perder a imutabilidade
        if self.tp1_mode in DEFAULT_PATHS["tp1"] and self.tp1_path is None:
            object.__setattr__(self, "tp1_path", DEFAULT_PATHS["tp1"][self.tp1_mode])
        if self.tp2_mode in DEFAULT_PATHS["tp2"] and self.tp2_path is None:
            object.__setattr__(self, "tp2_path", DEFAULT_PATHS["tp2"][self.tp2_mode])

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if env is None else env
        fault = (env.get("SIMULATE_FAULT") or "").strip() or None
        s = cls(
            tp1_url=env.get("TP1_SERVICE_URL", cls.tp1_url).rstrip("/"),
            tp2_url=env.get("TP2_SERVICE_URL", cls.tp2_url).rstrip("/"),
            tp1_mode=_as_choice(env, "TP1_MODE", cls.tp1_mode, TP1_MODES),
            tp2_mode=_as_choice(env, "TP2_MODE", cls.tp2_mode, TP2_MODES),
            tp1_path=(env.get("TP1_PATH") or "").strip() or None,
            tp2_path=(env.get("TP2_PATH") or "").strip() or None,
            timeout_seconds=_as_float(env, "TIMEOUT_SECONDS", cls.timeout_seconds),
            max_retries=_as_int(env, "MAX_RETRIES", cls.max_retries),
            retry_backoff_seconds=_as_float(env, "RETRY_BACKOFF_SECONDS", cls.retry_backoff_seconds),
            use_mock_services=_as_bool(env.get("USE_MOCK_SERVICES")),
            simulate_fault=fault,
            min_confidence_threshold=_as_float(env, "MIN_CONFIDENCE_THRESHOLD", cls.min_confidence_threshold),
            min_margin_threshold=_as_float(env, "MIN_MARGIN_THRESHOLD", cls.min_margin_threshold),
            retrieval_k=_as_int(env, "RETRIEVAL_K", cls.retrieval_k),
            top_n=_as_int(env, "TOP_N", cls.top_n),
            llm_provider=_as_choice(env, "LLM_PROVIDER", cls.llm_provider, LLM_PROVIDERS),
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
        if not 1 <= self.retrieval_k <= 20:      # limite do TP2 real (/search e /skills/recommend)
            raise ValueError("RETRIEVAL_K deve estar entre 1 e 20")
        if not 1 <= self.top_n <= 20:
            raise ValueError("TOP_N deve estar entre 1 e 20")
        if self.tp1_mode not in TP1_MODES or self.tp2_mode not in TP2_MODES:
            raise ValueError(f"TP1_MODE deve ser {TP1_MODES} e TP2_MODE {TP2_MODES}")
        for name in ("tp1_url", "tp2_url"):
            if not getattr(self, name).startswith(("http://", "https://")):
                raise ValueError(f"{name.upper().replace('_URL', '_SERVICE_URL')} deve começar com http:// ou https://")
        for name in ("tp1_path", "tp2_path"):
            if not getattr(self, name).startswith("/"):
                raise ValueError(f"{name.upper()} deve começar com '/'")


def get_settings(dotenv_path: str | Path = ".env") -> Settings:
    """Carrega .env (se existir) e devolve Settings validado."""
    load_dotenv(dotenv_path)
    return Settings.from_env()
