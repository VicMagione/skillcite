"""Política de abstenção do TP3

Decide RESPONDER ou ABSTER ou PEDIR_ESCLARECIMENTO a partir dos sinais já produzidos
pela Parte B (EvidenceSet + DraftAnswer), sem chamadas de rede. Pura e testável.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from app.config import Settings
from app.evidence.answer import DraftAnswer
from app.evidence.citations import verify_citations
from app.evidence.hybrid import EvidenceSet


class Decision(str, Enum):
    RESPONDER = "RESPONDER"
    ABSTER = "ABSTER"
    PEDIR_ESCLARECIMENTO = "PEDIR_ESCLARECIMENTO"


@dataclass
class DecisionResult:
    decision: Decision
    justification: str
    reasons: List[str] = field(default_factory=list)


def decide(es: EvidenceSet, draft: Optional[DraftAnswer], settings: Settings) -> DecisionResult:
    """Aplica as regras por prioridade; a primeira que dispara decide.

    1. TP2 indisponível          -> ABSTER
    2. Sem candidatos (OOD)      -> ABSTER
    3. Sem evidência suficiente  -> PEDIR_ESCLARECIMENTO
    4. TP1 falhou, há evidência  -> ABSTER
    5. Resposta não fundamentada -> ABSTER
    6. Citações inválidas        -> ABSTER (defensivo; template já garante)
    7. Caso contrário            -> RESPONDER
    """
    reasons: List[str] = []
    status = es.status()

    if status == "RECUPERACAO_INDISPONIVEL":
        reasons.append("tp2_indisponivel: recuperação não respondeu")
        return DecisionResult(
            Decision.ABSTER,
            "O serviço de recuperação está temporariamente indisponível; "
            "não é possível fundamentar uma resposta agora. Tente novamente em instantes.",
            reasons,
        )

    if status == "SEM_CANDIDATOS":
        reasons.append("sem_candidatos: recuperação não retornou itens")
        return DecisionResult(
            Decision.ABSTER,
            "Não encontrei nenhum exercício ou estratégia no corpus que corresponda a esta consulta. "
            "O assistente cobre exercícios, skills e estratégias de resolução presentes no acervo.",
            reasons,
        )

    if status == "SEM_EVIDENCIA_SUFICIENTE":
        reasons.append("sem_evidencia_suficiente: candidatos abaixo do limiar de similaridade")
        return DecisionResult(
            Decision.PEDIR_ESCLARECIMENTO,
            "Não encontrei evidência suficiente no corpus para recomendar uma estratégia. "
            "Informe as restrições, o formato de entrada e um exemplo do problema.",
            reasons,
        )

    # status == COM_EVIDENCIA a partir daqui
    if es.classification is None and es.errors:
        reasons.append(f"tp1_falhou: {', '.join(sorted({e.service for e in es.errors}))}")
        return DecisionResult(
            Decision.ABSTER,
            "O classificador de skills está indisponível; a resposta ficaria sem a camada de skills "
            "previstas. Posso responder apenas com base na recuperação — reformule a consulta ou "
            "tente novamente.",
            reasons,
        )

    if draft is None or not draft.grounded:
        problems = "; ".join(draft.report.problems) if (draft is not None and draft.report is not None) else "resposta ausente"
        reasons.append(f"resposta_nao_fundamentada: {problems}")
        return DecisionResult(
            Decision.ABSTER,
            "Não consegui produzir uma resposta com citações válidas para esta consulta. "
            "Reformule a pergunta ou forneça mais contexto.",
            reasons,
        )

    # Verificação defensiva final (o template já garante, mas confirmamos antes de exibir)
    check = verify_citations(draft.text, es)
    if not check.valid:
        reasons.append(f"citacoes_invalidas: {check.report()}")
        return DecisionResult(
            Decision.ABSTER,
            "A resposta gerada não passou na verificação de citações; por segurança, não a exibo.",
            reasons,
        )

    reasons.append("fundamentada: todas as afirmações citam evidências da requisição")
    return DecisionResult(
        Decision.RESPONDER,
        "Resposta fundamentada nas evidências recuperadas desta requisição.",
        reasons,
    )