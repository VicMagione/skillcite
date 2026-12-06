"""Smoke test manual:  python -m app "Encontre dois números que somam k"  (use USE_MOCK_SERVICES=true)

Não é a CLI do produto (Pessoa C): só mostra o que os clientes normalizaram e imprime os eventos de log.
Código de saída: 0 ok | 1 falha de serviço | 2 configuração/entrada inválida.
"""
import logging
import sys

from app.clients import build_clients
from app.config import get_settings
from app.errors import ServiceError
from app.logging_utils import request_context
from app.cli import main


def main(argv: list[str]) -> int:
    q = " ".join(argv) or "Encontre dois números em uma lista ordenada que somam um valor específico k."
    try:
        s = get_settings()
    except ValueError as e:
        print(f"Configuração inválida: {e}", file=sys.stderr)
        return 2
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    tp1, tp2 = build_clients(s)
    code = 0
    with request_context() as rid, tp1, tp2:
        print(f"request_id={rid} mock={s.use_mock_services} tp1_mode={s.tp1_mode} tp2_mode={s.tp2_mode}")
        for name, call in (("TP1", lambda: tp1.predict(q)), ("TP2", lambda: tp2.recommend(q))):
            try:
                res = call()
                print(f"{name}:", res if name == "TP1" else [e.as_reference() for e in res.results])
            except ValueError as e:
                print(f"Entrada inválida: {e}", file=sys.stderr)
                return 2
            except ServiceError as e:
                print(f"FALHA {name}:", e.user_message())
                code = 1
    return code


if __name__ == "__main__":
    raise SystemExit(main()) # Remocao dos parâmetros
