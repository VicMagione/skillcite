# Especificação de Contratos de Integração — TP3

> Os clientes (`app/clients/`) falam com **três formatos** de serviço e normalizam todos para os mesmos
> modelos (`Classification`, `Evidence`). O formato é escolhido no `.env` (`TP1_MODE`, `TP2_MODE`); nenhum
> código do TP1/TP2 é importado (integração só por HTTP).

## 1. Tabela de contratos

| Componente | Modo (`.env`) | Método e endpoint | Entrada | Saída (200) | Erros (HTTP → exceção) | Timeout | Responsável pelo contrato |
|---|---|---|---|---|---|---|---|
| **TP1** classificador | `standalone` (esqueleto) | `POST /predict` | `{"text": str}` | `{"skills": [str], "scores"\|"confidence": {skill: 0..1}}` | ver §2 | `TIMEOUT_SECONDS` (5,0 s) | definido no esqueleto do TP3; **sem serviço real conhecido** |
| **TP1** classificador | `repo` | `POST /predict` | `{"enunciado": str}` | `{"skills": [{"skill": str, "confidence": 0..1}], "model_version", "input_length"}` | 422 se `enunciado` vazio | idem | repositório do TP1 (`api/main.py`, `api/schemas.py`) |
| **TP1** classificador | `embedded` | `POST /skills/recommend` | `{"query": str, "top_n": int}` | `methods.supervised_tp1.skills = [{"name", "score", "above_threshold"}]` | 400 `{detail:{code,message}}`; 503 `SERVICE_UNAVAILABLE` | idem | TP2, Pessoa C (`api/skills.py`) |
| **TP2** recuperação | `search` | `GET /search?q=&k=` | `q` não vazio, `k` 1..20 | `results[] = {exercise_id, title_pt, similarity_score, difficulty, skills, snippet}` | 400 `INVALID_QUERY`; **422** (lista do FastAPI) se `k` inválido | idem | TP2, Pessoa B (`api/main.py`) |
| **TP2** recuperação | `generic` (esqueleto) | `POST /skills/recommend` | `{"query": str, "k": int}` | `{"results": [{id, title, score, topics}]}` (sem `snippet`) | ver §2 | idem | definido no esqueleto do TP3; **não corresponde ao serviço real** |
| **Clientes / integração** | — | — | — | `Classification`, `RetrievalResult` | `ServiceError` e subclasses | `MAX_RETRIES` (1) com backoff | Pessoa A |

Combinações usuais: **dois serviços** (`TP1_MODE=repo`, `TP2_MODE=search`, TP1 em `:8001` e TP2 em `:8002`
— os dois repositórios publicam a porta 8000 e precisam de mapeamento diferente) ou **só o TP2**
(`TP1_MODE=embedded`, `TP2_MODE=search`, ambos na mesma URL). O padrão do código (`standalone`/`generic`)
reproduz o esqueleto e é o que os mocks usam por padrão.

## 2. Códigos de erro (o que os clientes levantam)

| Situação | Exceção (`app/errors.py`) | `kind` | Repete? | Mensagem ao usuário |
|---|---|---|---|---|
| Timeout de leitura/conexão | `ServiceTimeout` | `timeout` | sim (`MAX_RETRIES`) | "…temporariamente indisponível (timeout)…" |
| Conexão recusada / DNS | `ServiceUnavailable` | `connection` | sim | "…indisponível (connection)…" |
| HTTP 5xx (inclui 503 do recomendador) | `ServiceUnavailable` | `http_status` | sim | "…indisponível (http_status)…" |
| HTTP 4xx (ex.: `k` inválido, campo errado) | `ServiceRejected` | `rejected` | **não** | "…recusou a requisição (HTTP 4xx)…" |
| HTTP 200 fora do contrato / corpo não JSON | `ContractViolation` | `invalid_response` | não | "…indisponível (invalid_response)…" |
| Consulta vazia ou `k` fora de 1..20 | `ValueError` (antes de qualquer chamada) | — | — | — |

Nenhuma falha produz resultado "inventado": o cliente lança exceção e quem orquestra decide (ABSTER/degradar).

## 3. Normalização para o contrato de referência

`Evidence.as_reference()` produz o item do dossiê: `{"id": "E1", "title", "snippet", "rank", "source_id": "<id do exercício>", "score", "topics"}`.
`E<n>` é a posição no ranking (ordem decrescente de score, desempate estável); itens duplicados do TP2 são descartados
para não ganharem dois marcadores. `snippet` só existe no modo `search`; no modo `generic` fica `""`.
`Classification.skills` são as skills **previstas** pelo serviço; `scores` guarda os scores informados
(no modo `embedded` inclui também as abaixo do limiar; `skills` só as com `above_threshold=true`).

## 4. Mocks (identificados como mock)

`USE_MOCK_SERVICES=true` troca o transporte HTTP por `httpx.MockTransport` (`app/mocks/`). Todo log dos clientes
carrega `"mock": true`; as respostas nos formatos reais levam `"_mock": true` e `warnings: ["MOCK: …"]`.
Os resumos (`snippet`) dos mocks são **fictícios**. Falhas simuladas (`SIMULATE_FAULT`): `TP1_`/`TP2_` +
`TIMEOUT | UNAVAILABLE | INVALID | CONN_ERROR`. Os mocks `repo`/`embedded`/`search` rejeitam rota ou campo errado
(404/422), como os serviços reais, para que um cliente com o contrato errado falhe nos testes.

## 5. Observabilidade e dados (parte dos clientes)

- Eventos JSON (`tp3`), todos com `ts` e `request_id`:
  - `service_ok`: `service`, `mock`, `latency_ms`, `attempt`, `version`;
  - `service_error`: falha transitória ou 4xx, com `kind`, `status` e `attempt`;
  - `service_failed`: falha final, com `kind` e `message`. Inclui **violação de contrato** (`kind=invalid_response`,
    `status=200`): campo ausente, tipo inválido, score fora de 0..1 ou corpo que não é JSON. Violação não é repetida.
- **Versão dos serviços:** `version` vem de `model_version` (TP1 `repo`) ou `embedding_contract_version` (TP2 e
  modo `embedded`), e fica `null` quando o contrato não traz versão (formatos do esqueleto). O mesmo valor fica em
  `Classification.service_version` e `RetrievalResult.service_version` para o orquestrador registrar no fluxo.
- `request_context()` (em `app/logging_utils.py`) liga um `request_id` a todos os
  eventos e ao header `X-Request-ID` enviado aos serviços.
- **Não são registrados**: texto da consulta, corpo de resposta, chaves/tokens. O log do `httpx` (que gravaria a URL
  do `GET /search?q=…`) é silenciado em `WARNING`. A consulta trafega apenas entre o integrador e os serviços
  configurados (locais/Docker); PII no texto de entrada não é filtrada pelos clientes.

## 6. Situações de integração (para o dossiê)

**Situação 1 — contrato do esqueleto ≠ serviços reais (falha controlada, corrigida).**
*Causa:* o esqueleto do TP3 assume `POST /predict {"text"}` → `skills: [str]` e `POST /skills/recommend` → `results`;
o TP1 real recebe `enunciado` e devolve `skills: [{skill, confidence}]`, e o `/skills/recommend` real devolve
`methods.{supervised_tp1,retrieval,hybrid}` (sem `results`; o `snippet` só existe em `GET /search`).
*Reprodução:* `TP2Client.parse_response(<resposta real de /skills/recommend>, mode="generic")` →
`ContractViolation: campo 'results' ausente`; `TP1Client.parse_response(<resposta do TP1 real>)` →
`ContractViolation: campo 'skills' ausente ou não é list[str]` (fixtures em `tests/fixtures/`, testes em
`tests/test_real_contracts.py`). Contra os serviços reais, o cliente antigo falharia com 4xx/violação em toda chamada.
*Correção:* modos `repo`, `embedded` e `search` + normalização única.
*Execução real (06/12/2026):* `pytest -m live` passou 2/2 contra os serviços **reais** (registro em
`evaluation/RESULTADOS.md`); os testes do CI continuam usando mocks e fixtures.

**Situação 2 — risco/limitação observados nos repositórios enviados.**
(a) O `GET /search` do TP2 responde **422** (lista padrão do FastAPI) para `k` inválido, em vez de `400 {code,message}` — desvio já listado no README do TP2;
os clientes tratam como `ServiceRejected` e validam `k` (1..20) antes de chamar. *Remanescente:* correção no TP2 pendente.
(b) No snapshot do TP1 enviado, `api/model.py` (modo `real`, usado pelo `docker-compose.yml`) carrega `artifacts/thresholds.pkl`,
mas esse arquivo **não está** na pasta `artifacts/` do zip (só `vectorizer.pkl`, `mlb.pkl`, `modelo_baseline.pkl`, `modelo_skills.keras`).
Se o arquivo realmente faltar no repositório, o TP1 não sobe em modo `real` — é preciso rodar `src/export_artifacts.py` ou usar `MODEL_MODE=mock`.
*Não confirmado em execução* (o container não foi subido aqui); conferir antes de citar como defeito.
*Atualização (06/12/2026):* confirmado na avaliação (defeito D4 em `evaluation/RESULTADOS.md`) e corrigido no TP1 versionando `artifacts/thresholds.pkl` (merge `93f98ce` no `master` do TP1).
