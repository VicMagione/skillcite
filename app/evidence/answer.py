"""Formatação da resposta fundamentada a partir do EvidenceSet.

- `compose_answer` (determinístico, padrão): só escreve afirmações ligadas a evidências, cada uma com [E#].
- `build_generation_prompt`: instrução para um componente gerativo opcional (Ollama/Gemini/Groq...).
  O texto gerado passa por `verify_citations`; se falhar, é descartado e usa-se o template determinístico.
Nenhum raciocínio interno do modelo é guardado: só prompt, saída, parâmetros e evidências.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from app.evidence.citations import CitationReport, verify_citations
from app.evidence.hybrid import EvidenceSet
from app.logging_utils import log_event

NO_EVIDENCE_TOKEN = "SEM_EVIDENCIA"


@dataclass
class DraftAnswer:
    text: str                      # vazio quando não há evidência suficiente para afirmar nada
    report: CitationReport | None
    origin: str                    # "template" | "llm" | "llm_rejeitado->template" | "sem_evidencia"
    prompt: str | None = None      # prompt enviado ao gerador (se houver)
    raw_generation: str | None = None

    @property
    def grounded(self) -> bool:
        return bool(self.text) and self.report is not None and self.report.valid


def evidence_block(es: EvidenceSet) -> str:
    """Bloco de evidências (mesmo formato no prompt e na exibição de fontes)."""
    lines = []
    for i in es.items:
        lines.append(f"[{i.marker}] {i.title} (exercício {i.source_id}; similaridade {i.similarity:.2f}; "
                     f"skills: {', '.join(i.topics) or '—'})\n     trecho: “{i.snippet}”")
    return "\n".join(lines)


def compose_answer(es: EvidenceSet) -> DraftAnswer:
    if not es.has_evidence:
        return DraftAnswer(text="", report=None, origin="sem_evidencia")
    lines = ["Problemas do acervo mais próximos da sua consulta:"]
    for i in es.items:
        lines.append(f"- {i.title} (exercício {i.source_id}): “{i.snippet}” [{i.marker}]")
    if es.supported_skills:
        lines.append("Skills previstas pelo classificador e confirmadas nas evidências:")
        for skill, refs in es.supported_skills.items():
            lines.append(f"- {skill} {''.join(f'[{r}]' for r in refs)}")
    text = "\n".join(lines)
    return DraftAnswer(text=text, report=verify_citations(text, es), origin="template")


def build_generation_prompt(es: EvidenceSet) -> str:
    skills = ", ".join(es.supported_skills) or "nenhuma confirmada"
    return (
        "Você é um assistente de estudo de algoritmos. Responda em português à CONSULTA usando SOMENTE "
        "os TRECHOS abaixo. Regras obrigatórias:\n"
        "1. Toda frase deve terminar com ao menos um identificador entre colchetes, ex.: [E1] ou [E1][E2].\n"
        "2. Use apenas os identificadores listados; não invente exercícios, títulos, números ou skills.\n"
        "3. Não use conhecimento externo aos trechos.\n"
        f"4. Se os trechos não bastarem para responder, escreva apenas {NO_EVIDENCE_TOKEN}.\n"
        "5. Não explique seu raciocínio; escreva só a resposta final.\n\n"
        f"CONSULTA: {es.query}\n"
        f"SKILLS PREVISTAS E CONFIRMADAS NAS EVIDÊNCIAS: {skills}\n"
        f"TRECHOS:\n{evidence_block(es)}\n"
    )


def generate_answer(es: EvidenceSet, generator: Callable[[str], str] | None = None) -> DraftAnswer:
    """Usa o gerador se houver; aceita sua saída só se passar na verificação de citações."""
    if generator is None or not es.has_evidence:
        return compose_answer(es)
    prompt = build_generation_prompt(es)
    try:
        raw = (generator(prompt) or "").strip()
    except Exception as exc:  # gerador é opcional: falha dele não derruba a resposta
        log_event("generation_failed", error=type(exc).__name__)
        fallback = compose_answer(es)
        fallback.origin, fallback.prompt = "llm_falhou->template", prompt
        return fallback
    if raw == NO_EVIDENCE_TOKEN:
        return DraftAnswer(text="", report=None, origin="llm_sem_evidencia", prompt=prompt, raw_generation=raw)
    report = verify_citations(raw, es)
    if report.valid:
        return DraftAnswer(text=raw, report=report, origin="llm", prompt=prompt, raw_generation=raw)
    log_event("generation_rejected", problems=report.problems)
    fallback = compose_answer(es)
    fallback.origin, fallback.prompt, fallback.raw_generation = "llm_rejeitado->template", prompt, raw
    return fallback
