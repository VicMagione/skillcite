"""CLI do assistente RAG

Uso:
    python -m app "como inverter uma lista encadeada?"
    python -m app --json "..."        # saída JSON para o dossiê
    echo "consulta" | python -m app   # lê de stdin

Exit codes:
    0 = RESPONDER
    1 = ABSTER ou PEDIR_ESCLARECIMENTO
    2 = entrada/config inválida
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from typing import Optional, Sequence

from app.clients import build_clients
from app.config import get_settings
from app.decision.messages import empty_input_message, format_degraded, service_error_message
from app.decision.policy import Decision, decide
from app.errors import ServiceError
from app.evidence import (DraftAnswer, append_record, build_record, compare_strategies,
                          generate_answer, retrieve_evidence)
from app.evidence.params import EvidenceParams
from app.logging_utils import request_context


def run_query(query: str, *, as_json: bool = False, generator=None,
              settings=None, params: Optional[EvidenceParams] = None) -> tuple[int, dict]:
    """Executa o fluxo completo. Retorna (exit_code, payload)."""
    settings = settings or get_settings()
    params = params or EvidenceParams.from_env()

    if not query or not query.strip():
        payload = {"decision": "ABSTER", "message": empty_input_message()}
        if not as_json:
            print(payload["message"], file=sys.stderr)
        return 2, payload

    tp1, tp2 = build_clients(settings)
    with request_context() as request_id, tp1, tp2:
        # retrieve_evidence NÃO recebe request_id: ele lê de current_request_id()
        es = retrieve_evidence(query, tp1, tp2, params)
        draft = generate_answer(es, generator) if es.has_evidence else None
        result = decide(es, draft, settings)

        # build_record recusa RESPONDER sem citação válida -> ValueError; nunca deve acontecer aqui
        rec = build_record(es, draft, result.decision.value, result.justification, rota="cli")
        append_record(rec)

        payload = {
            "request_id": es.request_id,
            "decision": result.decision.value,
            "justification": result.justification,
            "reasons": result.reasons,
            "skills": list(es.classification.skills) if es.classification else [],
            "evidences": [i.as_dict() for i in es.items],
            "answer": draft.text if (draft and draft.grounded and result.decision == Decision.RESPONDER) else "",
            "errors": [f"{e.service}:{e.kind}" for e in es.errors],
            "compare": compare_strategies(es) if es.has_evidence else {},
        }

        if as_json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            _print_human(es, draft, result)

        return (0 if result.decision == Decision.RESPONDER else 1), payload


def _print_human(es, draft, result) -> None:
    print("=" * 60)
    print(f"request_id: {es.request_id}")
    print(f"consulta   : {es.query!r}")
    print("-" * 60)
    if es.classification:
        top = es.classification.skills[:5]
        print(f"skills     : {top} (top_score={es.classification.top_score:.2f}, "
              f"margin={es.classification.margin:.2f})")
    elif es.errors:
        print("skills     : <indisponível>")
    print(f"evidências : {len(es.items)}")
    for i in es.items:
        print(f"  [{i.marker}] {i.title} (source_id={i.source_id}, rank={i.tp2_rank}, "
              f"sim={i.similarity:.2f})")
    print("-" * 60)
    if result.decision == Decision.RESPONDER and draft is not None and draft.grounded:
        print(draft.text)
    else:
        print(format_degraded(result, es))
    print("-" * 60)
    print(f"decisão    : {result.decision.value}")
    print("=" * 60)


def configure_logging() -> None:
    """Eventos estruturados do logger `tp3` (uma linha JSON por evento) em stderr, e opcionalmente
    em LOG_FILE (append). stdout fica só com a saída ao usuário (humana ou --json)."""
    logger = logging.getLogger("tp3")
    if getattr(logger, "_tp3_configured", False):
        return
    logger.setLevel(os.environ.get("LOG_LEVEL", "INFO").upper())
    logger.propagate = False
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stderr)]
    if log_file := os.environ.get("LOG_FILE", "").strip():
        os.makedirs(os.path.dirname(os.path.abspath(log_file)), exist_ok=True)
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    for h in handlers:
        h.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(h)
    logger._tp3_configured = True


def main(argv: Optional[Sequence[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):   # console do Windows (cp1252) embaralha acentos
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    configure_logging()
    parser = argparse.ArgumentParser(prog="app", description="Assistente RAG fundamentado (TP3)")
    parser.add_argument("query", nargs="?", help="consulta (ou via stdin)")
    parser.add_argument("--json", action="store_true", help="saída JSON")
    args = parser.parse_args(argv)

    query = args.query
    if not query and not sys.stdin.isatty():
        query = sys.stdin.read().strip()

    if not query:
        print(empty_input_message(), file=sys.stderr)
        return 2

    try:
        code, _ = run_query(query, as_json=args.json)
        return code
    except ValueError as e:            # entrada/config inválida
        print(f"Entrada inválida: {e}", file=sys.stderr)
        return 2
    except ServiceError as e:
        print(service_error_message(e), file=sys.stderr)
        return 1
    except Exception:                  # nunca vazar stack trace para o usuário
        print("Erro inesperado ao processar a consulta.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())