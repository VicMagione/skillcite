# Artigo SBC (TP3)

| Arquivo | Conteúdo |
|---|---|
| `artigo.tex` | texto do artigo (modelo SBC, 12pt) |
| `referencias.bib` | referências citadas (estilo `sbc.bst`) |
| `sbc-template.sty`, `sbc.bst` | modelo oficial da SBC (estilo do documento e das referências) |
| `figuras/arquitetura.png` | Figura 1, arquitetura e fluxo de dados |
| `figuras/gerar_arquitetura.py` | gera a Figura 1 (`python artigo/figuras/gerar_arquitetura.py artigo/figuras/arquitetura.png`) |

## Compilar

O artigo usa os arquivos do modelo oficial da SBC (`sbc-template.sty` e `sbc.bst`), versionados nesta pasta. A área de texto do modelo tem 15 cm de largura (margens laterais de 3 cm).

**Overleaf:** crie um projeto em branco, envie o conteúdo de `artigo/` (inclusive `figuras/`, `sbc-template.sty` e `sbc.bst`) e defina `artigo.tex` como documento principal.

**Local** (com LaTeX instalado), dentro de `artigo/`:

```bash
pdflatex artigo && bibtex artigo && pdflatex artigo && pdflatex artigo
```

## Origem dos números

| Seção | Fonte |
|---|---|
| 4.1, métricas do TP1 | `artifacts/avaliacao_final.json` e `artifacts/neural_metrics.json` do repositório do TP1. **Não** use o `ANALISE_FINAL.md` do TP1: ele traz métricas "simuladas" (F1 ≈ 0,70) que não correspondem aos artefatos. |
| 4.1, métricas do TP2 | `docs/artigo.md` do repositório do TP2, Tabelas 1 e 2 (experimento `final-001`) |
| 4.3 e Tabela 1 | `evaluation/six-cases.yaml` (`observed_mock`, `observed_real`) e `evaluation/runs/` |
| 5.1 e 5.2 | `evaluation/RESULTADOS.md` (comparação das estratégias, calibração, defeitos D1–D5) |

## Pendências antes da entrega

- [x] Compilar e conferir o limite de 4–6 páginas (sem referências): compilado em 06/12/2026, o corpo termina na página 6 e as referências ocupam o fim da 6 e a 7.
- [x] E-mails no `\address`, na ordem dos autores.
- [x] Departamento/campus: a equipe optou por deixar só a instituição e a disciplina.
- [x] Revisão cruzada dos níveis de fundamentação e dos julgamentos da Tabela 1: feita em 06/12/2026 (casos 1, 3 e 5 por Esther; 2 e 6 por Hugo; 4 por Evelyze), sem alterações; registro em `evaluation/six-cases.yaml` (`review_status`, `review_note`). Seção 5.3 atualizada.
