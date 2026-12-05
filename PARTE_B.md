# Parte B — Recuperação e Evidência

Consulta híbrida (TP1 + TP2), formatação e rastreabilidade das fontes e verificação programática das citações `[E1]`, `[E2]`.
Usa apenas os clientes da Parte A (`tp1.predict`, `tp2.recommend`); não altera `app/config.py` nem os clientes.
A decisão final (`RESPONDER` / `ABSTER` / `PEDIR_ESCLARECIMENTO`) e a interface são da Pessoa C.

## Estrutura
- `app/evidence/params.py`: `EvidenceParams` (k, limiar, alpha) lido do `.env`
- `app/evidence/hybrid.py`: regra de composição, `EvidenceSet` da requisição, `compare_strategies` (TP1 × TP2 × híbrida)
- `app/evidence/answer.py`: resposta determinística citada, prompt do gerador opcional e fallback seguro
- `app/evidence/citations.py`: `extract_citations` e `verify_citations`
- `app/evidence/trace.py`: `build_record` (Entrada, Predição, Recuperação, Resposta, Decisão, Justificativa) e `append_record` (JSONL)
- `app/evidence/__main__.py`: `python -m app.evidence` roda os seis casos e grava `evaluation/runs/evidencias.json`
- `tests/test_evidence.py`: 36 testes (sem rede)

## Regra de composição da arquitetura híbrida
1. O TP2 recebe o **texto original** da consulta e devolve `RETRIEVAL_K` candidatos. Os nomes das skills não são concatenados à consulta, porque o `/search` é semântico e misturar rótulos em inglês ao enunciado em português altera o embedding de forma pouco controlável.
2. **Critério de qualidade:** um candidato só vira evidência se `similaridade ≥ MIN_EVIDENCE_SIMILARITY` e se tiver texto citável (o `snippet`; na falta dele, como no modo `generic`, o título, marcado com `trecho_origem="title"`).
3. **As skills do TP1 orientam a ordenação:** `escore_híbrido = α·similaridade + (1−α)·cobertura`, em que `cobertura = |skills previstas ∩ skills do exercício| / |skills previstas|`. Sem predição (TP1 falhou ou não previu nada), `α = 1`.
4. Os `EVIDENCE_TOP_K` primeiros recebem os marcadores `E1..Ek` **na ordem final e só para aquela requisição**. O registro guarda `tp2_rank` (posição original), `source_id`, a similaridade, a cobertura e o escore híbrido.
5. **Uma recomendação específica só aparece se houver evidência recuperada que a apoie.** O texto da resposta contém somente afirmações ligadas a evidências. Skills previstas que não aparecem em nenhuma evidência ficam em `skills_sem_evidencia` (no registro) e **não** entram no texto.
6. Texto do corpus é dado, não instrução: marcadores `[E#]` dentro de títulos ou trechos são removidos antes do uso.

## Parâmetros

| Parâmetro | Valor | Como foi escolhido |
|---|---|---|
| `RETRIEVAL_K` (candidatos) | 5 | Padrão da Parte A, dentro do limite 1..20 do TP2. Dá margem para o reranqueamento sem trazer candidatos muito distantes. |
| `EVIDENCE_TOP_K` (citáveis) | 3 | O caso 1 exige ≥ 2 citações. Com 3, a resposta continua legível e cada item é verificável. |
| `MIN_EVIDENCE_SIMILARITY` | 0,50 | Separa os casos 1–3 e 6 (similaridades 0,69–0,95) do caso ambíguo 4 (0,42–0,44) nos mocks. É o mesmo limiar 0,5 do modo `embedded` do TP2. |
| `HYBRID_ALPHA` | 0,70 | A similaridade continua dominante, e as skills só desempatam ou reordenam candidatos próximos. Com 0,7, uma skill confirmada vale até 0,3. |

> **Atenção:** os valores acima foram ajustados com os **mocks** (scores fictícios). Antes da entrega, rodem `python -m app.evidence` com os serviços **reais** (`USE_MOCK_SERVICES=false`) e leiam as similaridades de todos os candidatos em `evaluation/runs/evidencias.json`. Escolham `MIN_EVIDENCE_SIMILARITY` entre o menor escore dos casos no domínio e o maior dos casos 4/5, e registrem no dossiê o valor final e os números observados.

## Verificação de citações (`verify_citations`)
A resposta só é válida se:
- (a) toda citação referencia uma evidência do `EvidenceSet` da **requisição corrente** (um `[E3]` de outra requisição é rejeitado);
- (b) toda afirmação (frase ou item de lista) tem ao menos uma citação válida;
- (c) existe ao menos uma citação.

Formatos aceitos: `[E1]`, `[E1][E2]`, `[E1, E2]`, `[E1; E3]`. Citações malformadas (`[E]`) são rejeitadas. Cabeçalhos terminados em `:` não contam como afirmação, e o texto entre aspas (o trecho) não é dividido em frases. O relatório lista as citações `citadas`, `desconhecidas`, `malformadas`, as `afirmacoes_sem_citacao` e as `evidencias_nao_citadas`.

## Componente gerativo (opcional)
`generate_answer(es, generator)` recebe qualquer função `prompt -> texto` (Ollama, Gemini, Groq...). O prompt (`build_generation_prompt`) exige que o modelo use **somente** os trechos recuperados, cite os identificadores recebidos em toda frase, responda `SEM_EVIDENCIA` se os trechos não bastarem e não exponha raciocínio.
A saída é verificada. Se for inválida, ou se o gerador falhar, ela é descartada e usa-se o template determinístico (`origem = "llm_rejeitado->template"` ou `"llm_falhou->template"`). Sem gerador (`LLM_PROVIDER=deterministic`), usa-se só o template.

## Uso (Pessoas C e D)
```python
from app.evidence import retrieve_evidence, generate_answer, build_record, append_record, compare_strategies

with request_context():
    es = retrieve_evidence(query, tp1, tp2)       # nunca levanta ServiceError: falhas ficam em es.errors
    draft = generate_answer(es)                    # ou generate_answer(es, generator=minha_llm)
    # Pessoa C decide com: es.classification (top_score, margin), es.status(), es.errors, draft.grounded
    rec = build_record(es, draft, decisao, justificativa)   # RESPONDER com citação inválida -> ValueError
    append_record(rec)                             # evaluation/runs/registros.jsonl
```
`es.status()` fornece um **sinal** à política de decisão, e não a decisão em si. Os valores possíveis são `COM_EVIDENCIA`, `SEM_EVIDENCIA_SUFICIENTE` (caso 4 nos mocks), `SEM_CANDIDATOS` (caso 5) e `RECUPERACAO_INDISPONIVEL` (TP2 fora). No caso 6 (TP1 em timeout), a recuperação continua e o status pode ser `COM_EVIDENCIA`, mas `es.errors` traz a falha do TP1. Cabe à política de abstenção decidir `ABSTER`, como pede o `six-cases.yaml`.

`compare_strategies(es)` mostra, para a mesma requisição, as skills do classificador, a ordem do TP2 e o resultado híbrido (com `ordem_mudou`), para a comparação das três estratégias no dossiê e no artigo (caso 2).

## Registro por resposta (`build_record`)
| Item | Campo |
|---|---|
| Entrada | `entrada` (texto exato) |
| Predição | `predicao.skills`, `confianca`, `top_score`, `margem`, `skills_corroboradas`, `skills_sem_evidencia` |
| Recuperação | `recuperacao.evidencias[]` (`id`, `source_id`, `title`, `tp2_rank`, `similarity`, `hybrid_score`, `trecho`) e `candidatos[]` com o motivo do descarte |
| Resposta | `resposta.texto`, `origem`, `verificacao_citacoes`, `prompt_gerador` |
| Decisão | `decisao` |
| Justificativa | `justificativa`, além de `parametros` e `falhas` |

O registro guarda a consulta exata porque é um artefato de avaliação. Por isso vai para `evaluation/runs/` e não para os logs `tp3`, que continuam sem o texto da consulta. O log `evidence_selected` registra apenas o status, as contagens, os marcadores e os parâmetros.

## Observabilidade
`build_record(..., rota="cli")` gera o bloco `observabilidade` e emite o log JSON `request_completed`, **sem o texto da consulta**. O bloco contém:
`request_id`, `horario`, `rota`, `versao_tp1`, `versao_tp2`, `latencia_tp1_ms`, `latencia_tp2_ms`, `n_recuperados`, `n_evidencias`, `decisao`, `codigos_erro` (ex.: `TP1:timeout`, `TP2:rejected:422`), `evidencias_citadas` (`E#`), `fontes_citadas` (ids dos exercícios), `status_evidencia`, `origem_resposta`, `tp1_ok` e `tp2_ok`.
Com os eventos `service_ok`/`service_error` da Parte A (mesmo `request_id`), dá para reconstruir o fluxo completo. Para a amostra do dossiê, use um registro `RESPONDER` (caso 1) e um `ABSTER` (caso 5 ou 6) de `evaluation/runs/registros.jsonl`.

## Apoio à rubrica de fundamentação
O registro traz `rubrica_auto`, que só **ajuda** o revisor:
- `c_marcadores_da_requisicao`: critério (c), verificado automaticamente (`ok`, `falhou` ou `n/a`);
- `toda_afirmacao_citada`;
- `sugestao_nivel`: um nível sugerido.

Os critérios (a) afirmação factual, (b) inferência/recomendação e (d) adequação da decisão, além do nível final, são **julgamento humano** (Pessoa D e revisor).

**Para o `evaluation/cases.yaml`:** os marcadores `E1`, `E2`... valem só dentro de uma requisição e mudam se o ranking mudar. Para a expectativa, registrem os **ids dos exercícios** (por exemplo, `expected_source_ids: [167, 1]`) e confiram com `fontes_citadas` no registro.

## Rodar
```bash
pytest tests/test_evidence.py
USE_MOCK_SERVICES=true python -m app.evidence          # seis casos com mocks
python -m app.evidence                                  # serviços reais (calibração do limiar)
```
