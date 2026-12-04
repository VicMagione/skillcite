"""Log estruturado (JSON por linha) — usado nos casos de falha (caso 6) e na observabilidade."""
from __future__ import annotations

import json
import logging
import time

logger = logging.getLogger("tp3")


def log_event(event: str, level: int = logging.INFO, **fields) -> None:
    payload = {"ts": round(time.time(), 3), "event": event, **fields}
    logger.log(level, json.dumps(payload, ensure_ascii=False, default=str))
