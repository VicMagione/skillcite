"""Roda a Parte B nos seis casos (ou numa consulta) e mostra os sinais de evidência.

    python -m app.evidence                    # seis casos de evaluation/six-cases.yaml
    python -m app.evidence "sua consulta"     # uma consulta

Usa o .env (serviços reais ou USE_MOCK_SERVICES=true). Grava evaluation/runs/evidencias.json com, por caso:
similaridades de TODOS os candidatos (para calibrar MIN_EVIDENCE_SIMILARITY), evidências selecionadas,
comparação das três estratégias e a verificação de citações da resposta-rascunho.
Não decide RESPONDER/ABSTER (isso é da política da Pessoa C).
"""
from __future__ import annotations

import dataclasses
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:      # permite rodar o arquivo direto ou de outra pasta
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)                     # .env e evaluation/ são lidos a partir da raiz do projeto

import yaml

from app.clients import build_clients
from app.config import get_settings
from app.evidence import EvidenceParams, compare_strategies, compose_answer, retrieve_evidence
from app.logging_utils import request_context


def run_one(query: str, settings, params: EvidenceParams) -> dict:
    tp1, tp2 = build_clients(settings)
    with request_context() as rid, tp1, tp2:
        es = retrieve_evidence(query, tp1, tp2, params)
        draft = compose_answer(es)
    return {"request_id": rid, "entrada": query, "status": es.status(),
            "falhas": [f"{e.service}:{e.kind}" for e in es.errors],
            "candidatos": [c.as_dict() for c in es.candidates],
            "estrategias": compare_strategies(es),
            "resposta_rascunho": draft.text,
            "verificacao": draft.report.as_dict() if draft.report else None}


def main(argv: list[str]) -> int:
    settings, params = get_settings(), EvidenceParams.from_env()
    if argv:
        cases = [{"id": "cli", "input_text": " ".join(argv)}]
    else:
        cases = yaml.safe_load((ROOT / "evaluation" / "six-cases.yaml").read_text(encoding="utf-8"))["cases"]
    out = []
    for c in cases:
        s = settings
        if c.get("simulate_fault") and settings.use_mock_services:
            s = dataclasses.replace(settings, simulate_fault=c["simulate_fault"])
        r = run_one(c["input_text"], s, params)
        r["caso"] = c["id"]
        out.append(r)
        sims = ", ".join(f"{x['similarity']:.2f}{'*' if x['aceito'] else ''}" for x in r["candidatos"]) or "—"
        ok = r["verificacao"]["valida"] if r["verificacao"] else None
        print(f"caso {c['id']}: status={r['status']} falhas={r['falhas'] or '—'} "
              f"similaridades=[{sims}] citacoes_validas={ok}")
    dest = ROOT / "evaluation" / "runs" / "evidencias.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"mock": settings.use_mock_services, "parametros": params.as_dict(),
                                "casos": out}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"(* = virou evidência)  detalhes em {dest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
