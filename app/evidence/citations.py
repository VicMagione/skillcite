"""Verificação programática de citações [E1], [E2]...

Uma resposta passa na verificação quando:
  (a) toda citação exibida referencia uma evidência do EvidenceSet da requisição CORRENTE;
  (b) toda afirmação (frase ou item de lista) tem ao menos uma citação válida;
  (c) há pelo menos uma citação (resposta sem evidência não é resposta fundamentada).
Linhas de cabeçalho (terminadas em ':') não são afirmações. Texto entre aspas (“…” ou "…") é tratado como
citação literal do trecho e não é dividido em frases.

Formatos aceitos: [E1]  [E1][E2]  [E1, E2]  [E1; E3]  [E1, 2].
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.evidence.hybrid import EvidenceSet

_GROUP = re.compile(r"\[\s*(E\s*\d+(?:\s*[,;]\s*E?\s*\d+)*)\s*\]", re.IGNORECASE)
_LOOSE = re.compile(r"\[\s*E[^\]]*\]", re.IGNORECASE)          # algo que parece citação mas é malformado
_QUOTED = re.compile(r"“[^”]*”|\"[^\"]*\"")
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
_TRAILING = re.compile(r"([.!?])((?:\s*\[\s*E[^\]]*\])+)", re.IGNORECASE)
_BULLET =re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")


def extract_citations(text: str) -> list[str]:
    """Marcadores na ordem em que aparecem, normalizados para 'E<n>' (com repetições)."""
    out: list[str] = []
    for g in _GROUP.finditer(text or ""):
        for part in re.split(r"[,;]", g.group(1)):
            n = re.sub(r"\D", "", part)
            if n:
                out.append(f"E{int(n)}")
    return out


def split_claims(text: str) -> list[str]:
    claims: list[str] = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.endswith(":"):
            continue
        if _BULLET.match(line):
            claims.append(line)            # item de lista = uma afirmação
            continue
        # citação logo após o ponto ("frase. [E1]") pertence à frase anterior: vira "frase [E1]."
        line = _TRAILING.sub(lambda m: m.group(2) + m.group(1), line)
        masked = _QUOTED.sub(lambda m: "Q" * len(m.group(0)), line)  # não quebra dentro de aspas
        start = 0
        for m in _SENT_SPLIT.finditer(masked):
            claims.append(line[start:m.start()].strip())
            start = m.end()
        claims.append(line[start:].strip())
    return [c for c in claims if c and not _GROUP.fullmatch(c)]


@dataclass
class CitationReport:
    request_id: str
    valid: bool
    cited: list[str] = field(default_factory=list)             # marcadores válidos citados (sem repetição)
    unknown: list[str] = field(default_factory=list)           # citados mas inexistentes nesta requisição
    malformed: list[str] = field(default_factory=list)
    uncited_claims: list[str] = field(default_factory=list)
    unused: list[str] = field(default_factory=list)            # evidências recuperadas e não citadas (informativo)
    problems: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"valida": self.valid, "citadas": self.cited, "desconhecidas": self.unknown,
                "malformadas": self.malformed, "afirmacoes_sem_citacao": self.uncited_claims,
                "evidencias_nao_citadas": self.unused, "problemas": self.problems}


def verify_citations(text: str, evidence: EvidenceSet, require_citation_per_claim: bool = True) -> CitationReport:
    allowed = evidence.markers
    found = extract_citations(text)
    cited = list(dict.fromkeys(m for m in found if m in allowed))
    unknown = list(dict.fromkeys(m for m in found if m not in allowed))
    wellformed = {g.group(0) for g in _GROUP.finditer(text or "")}
    malformed = [m for m in _LOOSE.findall(text or "") if m not in wellformed]

    uncited = []
    if require_citation_per_claim:
        for claim in split_claims(text):
            if not any(m in allowed for m in extract_citations(claim)):
                uncited.append(claim)

    problems = []
    if not (text or "").strip():
        problems.append("resposta vazia")
    if unknown:
        problems.append(f"citações que não pertencem à requisição {evidence.request_id}: {unknown}")
    if malformed:
        problems.append(f"citações malformadas: {malformed}")
    if uncited:
        problems.append(f"{len(uncited)} afirmação(ões) sem citação válida")
    if not cited:
        problems.append("nenhuma citação válida")
    return CitationReport(request_id=evidence.request_id, valid=not problems, cited=cited, unknown=unknown,
                          malformed=malformed, uncited_claims=uncited,
                          unused=sorted(allowed - set(cited), key=lambda m: int(m[1:])), problems=problems)
