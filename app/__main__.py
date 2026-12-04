"""Smoke test manual:  python -m app "Encontre dois números que somam k"  (use USE_MOCK_SERVICES=true)"""
import sys

from app.clients import build_clients
from app.config import get_settings
from app.errors import ServiceError

if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Encontre dois números em uma lista ordenada que somam um valor específico k."
    s = get_settings()
    tp1, tp2 = build_clients(s)
    try:
        print("TP1:", tp1.predict(q))
        print("TP2:", tp2.recommend(q))
    except ServiceError as e:
        print("FALHA:", e.user_message())
