"""Entrypoint de `python -m app`: delega para a CLI do produto (app/cli.py, Parte C).

    python -m app "como inverter uma lista encadeada?"
    python -m app --json "..."

Códigos de saída: 0 RESPONDER | 1 ABSTER/PEDIR_ESCLARECIMENTO/falha | 2 entrada ou configuração inválida.
"""
from app.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
