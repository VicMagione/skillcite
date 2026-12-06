# Parte C — Experiência e Abstenção

Interface CLI, mensagens de degradação graciosa e política de abstenção do assistente RAG
fundamentado. Consome **apenas** os contratos das Partes A (`app/clients`, `app/errors`,
`app/logging_utils`) e B (`app/evidence`: `retrieve_evidence`, `generate_answer`,
`build_record`, `append_record`, `compare_strategies`, `verify_citations`). Não reimplementa
nenhuma das duas.

A decisão final (`RESPONDER` / `ABSTER` / `PEDIR_ESCLARECIMENTO`) é **desta parte**, mas os
sinais que a alimentam vêm da Parte B (`EvidenceSet.status()`, `errors`, `classification`,
`DraftAnswer.grounded`). A Parte C só decide e apresenta.

## Estrutura

- `app/decision/policy.py` — `decide(es, draft, settings) -> DecisionResult`; função pura,
  sem rede, testável isoladamente. Regras em ordem de prioridade (abaixo).
- `app/decision/messages.py` — `service_error_message`, `empty_input_message`,
  `format_degraded`. Nenhuma mensagem vaza `str(e)` cru nem stack trace.
- `app/cli.py` — `run_query(...)` (fluxo completo, retorna `(exit_code, payload)`) e
  `main(argv=None)` (argparse). `--json` para o dossiê; sem `--json`, saída humana.
- `app/__main__.py` — entrypoint de `python -m app`.
- `tests/test_decision.py` — política isolada (7 cenários, sem rede).
- `tests/test_cli.py` — CLI end-to-end com mocks, cobrindo os seis casos.

## Política de abstenção

`decide()` aplica as regras **na ordem abaixo**; a primeira que dispara decide. A ordem vai
do mais grave (falha de serviço) ao mais brando (resposta fundamentada), para que uma falha
nunca seja mascarada por um sinal favorável posterior.

| # | Condição (sinal da Parte B) | Decisão | Justificativa exibida |
|---|---|---|---|
| 1 | `es.status() == "RECUPERACAO_INDISPONIVEL"` (TP2 fora) | `ABSTER` | Serviço de recuperação indisponível; não dá para fundamentar. |
| 2 | `es.status() == "SEM_CANDIDATOS"` (OOD / lista vazia) | `ABSTER` | Nenhum exercício/estratégia no corpus corresponde à consulta. |
| 3 | `es.status() == "SEM_EVIDENCIA_SUFICIENTE"` (ambíguo) | `PEDIR_ESCLARECIMENTO` | Sem evidência suficiente; pede restrições, formato e exemplo. |
| 4 | `es.classification is None and es.errors` (TP1 falhou, há evidência) | `ABSTER` | Classificador indisponível; resposta ficaria sem a camada de skills. |
| 5 | `draft is None or not draft.grounded` | `ABSTER` | Não foi possível produzir resposta com citações válidas. |
| 6 | `verify_citations(draft.text, es).valid` é falso (defensivo) | `ABSTER` | Resposta não passou na verificação de citações; não é exibida. |
| 7 | caso contrário | `RESPONDER` | Resposta fundamentada nas evidências desta requisição. |

Cada `DecisionResult` carrega `reasons: list[str]` com **um item por regra disparada** (trilha
objetiva para o dossiê), além da `justification` exibida ao usuário. A decisão é registrada
via `build_record(es, draft, decisao, justificativa, rota="cli")` — a Parte B valida que
`decisao ∈ {"RESPONDER","ABSTER","PEDIR_ESCLARECIMENTO"}` e recusa `RESPONDER` sem citação
válida (`ValueError`).

### Por que a regra 4 abstém (caso 6)

O caso 6 do `six-cases.yaml` tem `expected_decision: ABSTER` e a rubrica exige que a
**classificação de skills** seja exibida. Sem o TP1, a resposta ficaria sem a camada
preditiva e o registro sairia sem `predicao` — o que compromete a fundamentação. Por isso,
TP1 indisponível + evidência disponível → `ABSTER` (degradação segura), com a mensagem
explicando que o classificador está fora e que a recuperação continua disponível.
Se a equipe quiser, no futuro, uma degradação mais branda (responder só com a recuperação),
basta remover a regra 4 — mas então o registro e a rubrica precisam ser revistos.

### Parâmetros

A política **não** define limiares próprios: usa `Settings` (`min_confidence_threshold`,
`min_margin_threshold`) e `EvidenceParams` (`min_similarity`, `top_k`, `alpha`) já carregados
pelas Partes A e B. O limiar de similaridade usado no `es.status() == "SEM_EVIDENCIA_SUFICIENTE"`
vem de `MIN_EVIDENCE_SIMILARITY` (Parte B). Isso mantém a calibração em um só lugar.

## Mensagens de degradação

`service_error_message(err)` traduz um `ServiceError` (da Parte A) em texto compreensível,
sem stack trace:

| `err.kind` | Mensagem ao usuário |
|---|---|
| `timeout` | "O serviço de … não respondeu a tempo (timeout). Tente novamente em instantes." |
| `connection` | "Não foi possível conectar ao serviço de …. Verifique se ele está no ar." |
| `http_status` | "O serviço de … está temporariamente indisponível (HTTP N)." |
| `rejected` | "O serviço de … recusou a requisição (HTTP N). Verifique os parâmetros." |
| `invalid_response` | "O serviço de … respondeu fora do contrato esperado. A resposta foi descartada por segurança." |

`format_degraded(result, es)` acrescenta a lista de serviços com falha
(`es.errors`, ex.: `TP1: timeout`) abaixo da justificativa. `empty_input_message()` cobre
consulta vazia (exit 2).

Nenhuma mensagem inclui `str(exc)`, `repr`, traceback ou o texto da consulta.

## CLI

```bash
python -m app "como inverter uma lista encadeada?"     # saída humana
python -m app --json "..."                             # payload JSON para o dossiê
echo "consulta" | python -m app                        # lê de stdin