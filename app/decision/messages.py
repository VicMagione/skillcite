#Mensagens ao usuário para cada modo de degradação

from app.decision.policy import DecisionResult
from app.errors import ServiceError
from app.evidence.hybrid import EvidenceSet

_SERVICO = {"TP1": "classificador de skills", "TP2": "recuperação de evidências"}


def service_error_message(err: ServiceError) -> str:
    servico = _SERVICO.get(err.service, err.service)
    kind = err.kind
    if kind == "timeout":
        return f"O serviço de {servico} não respondeu a tempo (timeout). Tente novamente em instantes."
    if kind == "connection":
        return f"Não foi possível conectar ao serviço de {servico}. Verifique se ele está no ar."
    if kind == "http_status":
        return f"O serviço de {servico} está temporariamente indisponível (HTTP {err.status_code})."
    if kind == "rejected":
        return f"O serviço de {servico} recusou a requisição (HTTP {err.status_code}). Verifique os parâmetros."
    if kind == "invalid_response":
        return f"O serviço de {servico} respondeu fora do contrato esperado. A resposta foi descartada por segurança."
    return f"Falha ao consultar o serviço de {servico} ({kind})."


def empty_input_message() -> str:
    return "A consulta está vazia. Descreva o problema ou a estratégia que você quer investigar."


def format_degraded(result: DecisionResult, es: EvidenceSet) -> str:
    """Bloco exibido na CLI para decisões ABSTER/PEDIR_ESCLARECIMENTO."""
    linhas = [f"[{result.decision.value}] {result.justification}"]
    if es.errors:
        linhas.append("Serviços com falha nesta requisição:")
        for e in es.errors:
            linhas.append(f"  - {e.service}: {e.kind}")
    return "\n".join(linhas)