# Artigo SBC (TP3)

| Arquivo | Conteúdo |
|---|---|
| `artigo.tex` | texto do artigo (modelo SBC, 12pt) |
| `referencias.bib` | referências citadas (estilo `sbc.bst`) |
| `figuras/arquitetura.png` | Figura 1, arquitetura e fluxo de dados |
| `figuras/gerar_arquitetura.py` | gera a Figura 1 (`python artigo/figuras/gerar_arquitetura.py artigo/figuras/arquitetura.png`) |

## Compilar

O artigo usa os arquivos do modelo oficial da SBC (`sbc-template.sty` e `sbc.bst`), que não estão versionados aqui.

**Overleaf:** crie um projeto a partir do template "SBC Conferences Template", envie `artigo.tex`, `referencias.bib` e a pasta `figuras/`, e defina `artigo.tex` como documento principal.

**Local:** copie `sbc-template.sty` e `sbc.bst` do pacote do modelo SBC para esta pasta e rode:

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

- [ ] Compilar e conferir o limite de 4–6 páginas (sem referências). A extensão foi estimada pela contagem de palavras, não por compilação.
- [ ] Preencher departamento/campus e e-mails no `\address` (marcado com `TODO`).
- [ ] Revisão cruzada dos níveis de fundamentação e dos julgamentos da Tabela 1. O artigo declara que eles aguardam revisão (Seção 5.3); atualizar essa frase depois da revisão.
