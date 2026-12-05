"""Parte B — Recuperação e Evidência (consulta híbrida, rastreabilidade de fontes, verificação de citações)."""
from app.evidence.answer import DraftAnswer, build_generation_prompt, compose_answer, evidence_block, generate_answer
from app.evidence.citations import CitationReport, extract_citations, verify_citations
from app.evidence.hybrid import EvidenceItem, EvidenceSet, compare_strategies, retrieve_evidence, select_evidence
from app.evidence.params import EvidenceParams
from app.evidence.trace import append_record, build_record

__all__ = ["DraftAnswer", "build_generation_prompt", "compose_answer", "evidence_block", "generate_answer",
           "CitationReport", "extract_citations", "verify_citations", "EvidenceItem", "EvidenceSet",
           "compare_strategies", "retrieve_evidence", "select_evidence", "EvidenceParams",
           "append_record", "build_record"]
