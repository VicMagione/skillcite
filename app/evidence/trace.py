"""Registro rastreável de cada resposta avaliada (Entrada, Predição, Recuperação, Resposta, Decisão, Justificativa).

A decisão e a justificativa vêm da política da Pessoa C; aqui só montamos o registro e o gravamos em JSONL.
O registro guarda a consulta EXATA (é artefato de avaliação, não log operacional); por isso fica em arquivo
separado em evaluation/runs/ e não nos logs `tp3`.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from app.evidence.answer import DraftAnswer
from app.evidence.citations import verify_citations
from app.evidence.hybrid import EvidenceSet
from app.logging_utils import log_event

DECISIONS = ("RESPONDER", "ABSTER", "PEDIR_ESCLARECIMENTO")


def build_record(es: EvidenceSet, draft: DraftAnswer | None, decision: str, justification: str,
                 shown_text: str | None = None, rota: str = "assistente_rag") -> dict:
    """`shown_text`: texto final exibido ao usuário (se a Pessoa C acrescentar algo); padrão = draft.text.

    Se decision == RESPONDER, o texto exibido é re-verificado aqui: um RESPONDER com citação inválida
    é recusado (ValueError), para que nenhuma resposta não fundamentada seja registrada como válida.
    """
    if decision not in DECISIONS:
        raise ValueError(f"decisão inválida: {decision!r}; use {DECISIONS}")

    text = shown_text if shown_text is not None else (draft.text if draft else "")
    report = verify_citations(text, es) if text else None
    if decision == "RESPONDER" and (report is None or not report.valid):
        raise ValueError(f"RESPONDER exige citações válidas: {report.problems if report else ['sem texto']}")

    cls, ret = es.classification, es.retrieval
    now = time.time()
    # Só RESPONDER exibe o texto; em ABSTER/PEDIR_ESCLARECIMENTO o rascunho fica no registro para revisão,
    # mas suas citações NÃO contam como citadas (senão o log afirmaria fontes que o usuário nunca viu).
    shown = decision == "RESPONDER"
    cited = report.cited if (report and shown) else []
    tp1_err = next((e for e in es.errors if e.service == "TP1"), None)
    tp2_err = next((e for e in es.errors if e.service == "TP2"), None)
    # Bloco de observabilidade: sem texto da consulta, chaves ou raciocínio de LLM. Vai também para o log.
    obs = {
        "request_id": es.request_id,
        "horario": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(now)),
        "rota": rota,
        "versao_tp1": cls.service_version if cls else None,
        "versao_tp2": ret.service_version if ret else None,
        "latencia_tp1_ms": round(cls.latency_ms, 1) if cls else None,
        "latencia_tp2_ms": round(ret.latency_ms, 1) if ret else None,
        "n_recuperados": len(ret.results) if ret else 0,
        "n_evidencias": len(es.items),
        "decisao": decision,
        "codigos_erro": [f"{e.service}:{e.kind}" + (f":{e.status_code}" if e.status_code else "")
                         for e in es.errors],
        "evidencias_citadas": cited,
        "fontes_citadas": [es.by_marker(m).source_id for m in cited],
        "status_evidencia": es.status(),
        "origem_resposta": draft.origin if draft else None,
        "tp1_ok": tp1_err is None and cls is not None,
        "tp2_ok": tp2_err is None and ret is not None,
    }
    log_event("request_completed", **obs)
    record = {
        "request_id": es.request_id,
        "timestamp": round(now, 3),
        "observabilidade": obs,
        "entrada": es.query,
        "predicao": None if cls is None else {
            "skills": list(cls.skills),
            "confianca": {k: round(v, 4) for k, v in cls.scores.items()},
            "top_score": round(cls.top_score, 4), "margem": round(cls.margin, 4),
            "skills_corroboradas": es.supported_skills, "skills_sem_evidencia": es.unsupported_skills,
            "versao_servico": cls.service_version, "latencia_ms": round(cls.latency_ms, 1),
        },
        "recuperacao": {
            "status": es.status(),
            "evidencias": [i.as_dict() for i in es.items],          # IDs, títulos, ranking/escores, trecho
            "candidatos": [c.as_dict() for c in es.candidates],     # inclui descartados e o motivo
            "versao_servico": ret.service_version if ret else None,
            "latencia_ms": round(ret.latency_ms, 1) if ret else None,
        },
        "parametros": es.params.as_dict(),
        "resposta": {"texto": text, "exibida": shown and bool(text), "origem": draft.origin if draft else None,
                     "verificacao_citacoes": report.as_dict() if report else None,
                     "prompt_gerador": draft.prompt if draft else None},
        "decisao": decision,
        "justificativa": justification,
        "falhas": [{"service": e.service, "kind": e.kind, "status": e.status_code, "mensagem": e.user_message()}
                   for e in es.errors],
        # Rubrica: só o critério (c) é automático; (a), (b), (d) e o nível final exigem revisão humana.
        "rubrica_auto": {
            "c_marcadores_da_requisicao": "n/a (sem texto)" if report is None else
                ("ok" if not report.unknown and not report.malformed else "falhou"),
            "toda_afirmacao_citada": None if report is None else not report.uncited_claims,
            "sugestao_nivel": _suggest_level(decision, report),
        },
    }
    return record


def _suggest_level(decision: str, report) -> str:
    """Sugestão para o revisor (não substitui o julgamento humano da rubrica)."""
    if decision in ("ABSTER", "PEDIR_ESCLARECIMENTO"):
        return "abstencao (revisar se a limitação foi explicada)"
    if report is None or report.unknown or report.malformed or not report.cited:
        return "nao fundamentada"
    if report.uncited_claims:
        return "parcial ou nao fundamentada (afirmação sem citação)"
    return "fundamentada nos marcadores (revisar (a) e (b))"


def append_record(record: dict, path: str | Path = "evaluation/runs/registros.jsonl") -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return p
