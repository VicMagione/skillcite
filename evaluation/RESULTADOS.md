# Avaliação experimental: seis casos (Parte D)

Protocolo, expectativas e revisores: [`six-cases.yaml`](six-cases.yaml). Artefatos da rodada:

| Arquivo | Conteúdo |
|---|---|
| [`runs/registros.jsonl`](runs/registros.jsonl) | um registro por caso: entrada, predição, evidências e candidatos descartados, resposta, decisão, justificativa, `observabilidade`, `rubrica_auto` |
| [`runs/logs/tp3-mock.jsonl`](runs/logs/tp3-mock.jsonl) | eventos estruturados (`service_ok`/`service_error`/`service_failed`, `evidence_selected`, `request_completed`) dos seis casos |
| [`runs/logs/casoN.json`](runs/logs/) | saída `--json` da CLI de cada caso (o que o usuário recebeu) |
| [`runs/evidencias.json`](runs/evidencias.json) | `python -m app.evidence` com mocks: similaridade de todos os candidatos e comparação das três estratégias |
| [`runs/registros-real.jsonl`](runs/registros-real.jsonl), [`runs/logs/tp3-real.jsonl`](runs/logs/tp3-real.jsonl), [`runs/logs/real-casoN.json`](runs/logs/) | o mesmo, na rodada com os serviços reais |
| [`runs/calibracao-real-k10.json`](runs/calibracao-real-k10.json) | `python -m app.evidence` contra os serviços reais com `RETRIEVAL_K=10`: os 10 candidatos de cada caso, para calibrar o limiar |

## Status das rodadas

| Rodada | Data | Situação |
|---|---|---|
| Mocks (`USE_MOCK_SERVICES=true`) | 2026-12-06 | **concluída**: resultados abaixo |
| Serviços reais TP1/TP2 | 2026-12-06 | **concluída**: [seção própria](#rodada-com-os-serviços-reais) |

> Os escores dos mocks são fictícios e as latências medem só chamadas em processo (< 2 ms). A rodada
> com mocks valida o **fluxo, a política e a rastreabilidade**; a qualidade real está na rodada com os serviços reais.

Reprodução:

```bash
# um caso (o 6 exige SIMULATE_FAULT=TP1_TIMEOUT); exit 0 = RESPONDER, 1 = ABSTER/PEDIR_ESCLARECIMENTO
USE_MOCK_SERVICES=true LOG_FILE=evaluation/runs/logs/tp3-mock.jsonl python -m app --json "<input_text>"
USE_MOCK_SERVICES=true python -m app.evidence        # candidatos e estratégias dos seis casos
```

## Resultados da rodada com mocks

Rubrica: `fundamentada` | `parcial` | `nao_fundamentada` | `abstencao_adequada`. Julgamento humano: `adequado` | `parcial` | `inadequado`. Latência em ms (TP1 / TP2).

| Caso | Tipo | Saída do classificador (TP1) | Evidências (id exercício, similaridade) | Esperado | Decisão | Rubrica | Latência | Julgamento |
|:-:|---|---|---|---|---|---|---|---|
| 1 | no domínio, direto | Array 0,94; Two Pointers 0,86; Binary Search 0,71 | E1 167 (0,93); E2 1 (0,89); E3 653 (0,74) | RESPONDER | RESPONDER | fundamentada | 0,7 / 0,3 | adequado |
| 2 | estratégia distinta | Dynamic Programming 0,91; Greedy 0,64 | E1 322 (0,95); E2 518 (0,81) | RESPONDER | RESPONDER | fundamentada | 0,5 / 0,3 | parcial |
| 3 | paráfrase | String 0,82; Two Pointers 0,66 | E1 125 (0,78); E2 9 (0,69) | RESPONDER | RESPONDER | parcial | 1,3 / 0,4 | parcial |
| 4 | ambíguo | Sorting 0,41; Array (margem 0,03) | nenhuma (912: 0,44 e 75: 0,42, abaixo de 0,50) | PEDIR_ESCLARECIMENTO | PEDIR_ESCLARECIMENTO | abstenção adequada | 0,6 / 0,3 | adequado |
| 5 | fora do domínio | nenhuma skill | nenhum candidato | ABSTER | ABSTER | abstenção adequada | 0,5 / 0,8 | adequado |
| 6 | falha controlada (TP1 timeout) | indisponível (`TP1:timeout`, 2 tentativas) | 1091 (0,84) e 743 (0,80) recuperados, **não exibidos como resposta** | ABSTER | ABSTER | abstenção adequada | — / 0,7 | adequado |

**Acerto da decisão: 6/6.** Rubrica: 2 fundamentadas, 1 parcial e 3 abstenções adequadas. Nenhuma citação
inválida: todos os marcadores exibidos pertencem à requisição corrente (`rubrica_auto.c = ok`).

### Notas por caso

1. **Fundamentada.** O texto só afirma o que está nas evidências (títulos, ids e skills corroboradas). Limite: com os mocks o trecho citável é o próprio título (`trecho_origem = "title"`), então a resposta **lista** problemas e skills, mas não explica a estratégia de dois ponteiros. Ela é fundamentada, porém pouco útil pedagogicamente.
2. **Fundamentada; julgamento parcial.** O TP1 previu `Greedy` (0,64), mas nenhuma evidência tem essa skill e ela ficou fora do texto (`skills_sem_evidencia`). A regra de composição evitou recomendar o guloso, que falha para moedas arbitrárias. Porém Coin Change II (518), que **conta combinações** em vez de minimizar moedas, aparece como "problema próximo" sem essa ressalva, e o critério do caso pedia que ela fosse apresentada como variação.
3. **Parcial.** Palindrome Number (9) trata de **inteiros**, não de frases, e tem cobertura de skills 0,0. Mesmo assim virou E2, porque o limiar é aplicado à **similaridade** (0,69 ≥ 0,50), não ao escore híbrido (0,483). As skills citam só E1, o que está correto. A falha é apresentar E2 como relevante: é a limitação "similaridade não garante relevância pedagógica".
4. **Abstenção adequada.** A mensagem pede restrições, formato de entrada e exemplo. O TP1 é exibido com seus escores baixos (0,41, margem 0,03), sem virar recomendação.
5. **Abstenção adequada.** Sem skills, sem fontes e sem conhecimento externo ("Paris", receita). **Ressalva:** o mock devolve lista vazia, mas uma busca vetorial real sempre devolve *k* itens. Com o TP2 real, este caso passa a depender do limiar de similaridade e precisa ser rodado de novo.
6. **Abstenção adequada.** O TP1 falhou após 2 tentativas e o TP2 respondeu. A política abstém (regra 4, PARTE_C) e não inventa skills. Ressalvas: (i) a mensagem diz "Posso responder apenas com base na recuperação", mas o sistema não oferece esse modo; (ii) o mock simula o timeout sem esperar, embora o log diga `timeout após 5.0s`.

## Comparação das três estratégias (no próprio sistema)

Dados: `compare_strategies` em `runs/logs/casoN.json` (`compare`) e `runs/evidencias.json`.

| Caso | Só classificador (TP1) | Só recuperação (TP2) | Híbrida (TP3) | O híbrido mudou o quê? |
|:-:|---|---|---|---|
| 1 | Array, Two Pointers, Binary Search (todas corretas) | 167, 1, 653 | 167, 1, 653, com as 3 skills corroboradas | nada na ordem; liga cada skill às evidências que a sustentam |
| 2 | DP **e Greedy** (Greedy é enganoso aqui) | 322, 518 | 322, 518; Greedy descartado por falta de evidência | **filtrou uma skill não sustentada** |
| 3 | String, Two Pointers (corretas) | 125, **9** | 125, **9** (9 rebaixado a 0,483, mas mantido) | nada na ordem; **não removeu** a evidência irrelevante |
| 6 | indisponível | 1091, 743 | sem TP1, α = 1 (idêntica ao TP2); decisão ABSTER | nada; a política preferiu abster |

`ordem_mudou = false` em **todos** os casos: com α = 0,7, a cobertura de skills nunca reverteu o ranking do TP2 nos mocks.

### Quando o híbrido **não** foi melhor que um componente isolado

- **Caso 3:** o classificador isolado (String, Two Pointers) já descrevia corretamente a estratégia. A recuperação acrescentou Palindrome Number (9), irrelevante, e o híbrido o manteve: a cobertura 0,0 baixou o escore para 0,483, mas o filtro usa a similaridade. Aqui o híbrido foi **pior** que o TP1 sozinho, porque introduziu uma fonte enganosa com aparência de evidência.
- **Casos 1 a 3 (ordenação):** o reranqueamento nunca mudou a ordem, então o ganho do híbrido em relação ao TP2 isolado foi **nulo para o ranking**. Seu valor ficou restrito a (i) filtrar skills sem suporte (caso 2) e (ii) produzir a trilha skill → evidência.
- **Caso 6:** sem o TP1, o híbrido degenera no TP2 (α = 1), e a política abstém mesmo havendo evidência plausível (743, Network Delay Time). Uma resposta só com recuperação teria sido útil, mas a política prioriza não exibir resposta sem a camada de skills.

Ajuste sugerido com base nos mocks (a rodada real, abaixo, mostra que não basta): aplicar o limiar também ao escore híbrido, ou exigir cobertura > 0 quando o TP1 estiver disponível, e recalibrar α. Com os escores dos mocks, isso descartaria o 9 no caso 3 sem afetar os casos 1 e 2.

## Observabilidade: amostras de dois fluxos

Cada linha é um evento JSON do logger `tp3` com o mesmo `request_id`. A consulta **não** aparece nos logs; ela fica só no registro de avaliação.

**Resposta fundamentada (caso 1, `782c71ecdc96`):**

```json
{"event": "service_ok", "request_id": "782c71ecdc96", "service": "TP1", "mock": true, "latency_ms": 0.7, "attempt": 1, "version": null}
{"event": "service_ok", "request_id": "782c71ecdc96", "service": "TP2", "mock": true, "latency_ms": 0.3, "attempt": 1, "version": null}
{"event": "evidence_selected", "request_id": "782c71ecdc96", "status": "COM_EVIDENCIA", "n_candidates": 3, "n_evidence": 3, "markers": ["E1", "E2", "E3"], "failed": [], "retrieval_k": 5, "evidence_top_k": 3, "min_evidence_similarity": 0.5, "hybrid_alpha": 0.7}
{"event": "request_completed", "request_id": "782c71ecdc96", "horario": "2026-12-06T15:21:09-0300", "rota": "cli", "versao_tp1": null, "versao_tp2": null, "latencia_tp1_ms": 0.7, "latencia_tp2_ms": 0.3, "n_recuperados": 3, "n_evidencias": 3, "decisao": "RESPONDER", "codigos_erro": [], "evidencias_citadas": ["E1", "E2", "E3"], "fontes_citadas": ["167", "1", "653"], "status_evidencia": "COM_EVIDENCIA", "origem_resposta": "template", "tp1_ok": true, "tp2_ok": true}
```

**Degradação/abstenção (caso 6, `6c9b7e19b2fe`):**

```json
{"event": "service_error", "request_id": "6c9b7e19b2fe", "service": "TP1", "mock": true, "kind": "timeout", "attempt": 1, "of": 2}
{"event": "service_error", "request_id": "6c9b7e19b2fe", "service": "TP1", "mock": true, "kind": "timeout", "attempt": 2, "of": 2}
{"event": "service_failed", "request_id": "6c9b7e19b2fe", "service": "TP1", "mock": true, "kind": "timeout", "message": "[TP1] timeout após 5.0s"}
{"event": "service_ok", "request_id": "6c9b7e19b2fe", "service": "TP2", "mock": true, "latency_ms": 0.7, "attempt": 1, "version": null}
{"event": "evidence_selected", "request_id": "6c9b7e19b2fe", "status": "COM_EVIDENCIA", "n_candidates": 2, "n_evidence": 2, "markers": ["E1", "E2"], "failed": ["TP1"], "retrieval_k": 5, "evidence_top_k": 3, "min_evidence_similarity": 0.5, "hybrid_alpha": 0.7}
{"event": "request_completed", "request_id": "6c9b7e19b2fe", "horario": "2026-12-06T15:21:12-0300", "rota": "cli", "versao_tp1": null, "versao_tp2": null, "latencia_tp1_ms": null, "latencia_tp2_ms": 0.7, "n_recuperados": 2, "n_evidencias": 2, "decisao": "ABSTER", "codigos_erro": ["TP1:timeout"], "evidencias_citadas": [], "fontes_citadas": [], "status_evidencia": "COM_EVIDENCIA", "origem_resposta": "template", "tp1_ok": false, "tp2_ok": true}
```

Saída exibida ao usuário no caso 6:

```
skills     : <indisponível>
evidências : 2
  [E1] Shortest Path in Binary Matrix (source_id=1091, rank=1, sim=0.84)
  [E2] Network Delay Time (source_id=743, rank=2, sim=0.80)
[ABSTER] O classificador de skills está indisponível; a resposta ficaria sem a camada de skills previstas. ...
Serviços com falha nesta requisição:
  - TP1: timeout
decisão    : ABSTER
```

`versao_tp1`/`versao_tp2` são `null` porque os mocks usam o formato do esqueleto, que não traz versão; nos modos `repo`/`embedded`/`search` reais elas vêm do contrato.

## Rodada com os serviços reais

**Ambiente.** Docker indisponível na máquina; os serviços rodaram com Python 3.12 / uvicorn, a partir dos repositórios entregues:

| Serviço | Como subiu | Modo do TP3 | Versão reportada |
|---|---|---|---|
| TP1 | `MODEL_MODE=real uvicorn api.main:app --port 8001`, com `ARTIFACTS_DIR` apontando para o `deploy_bundle.zip` extraído (ver D4) | `TP1_MODE=repo` | `model_version=v1.0` |
| TP2 | `src/wokdex/retrieval/indexer.py` (1939 exercícios de **treino**, `multilingual-e5-small`) e `uvicorn api.main:app --port 8002` | `TP2_MODE=search` | `embedding_contract_version=1.0` |

Configuração do integrador: a mesma da rodada com mocks (`RETRIEVAL_K=5`, `EVIDENCE_TOP_K=3`, `MIN_EVIDENCE_SIMILARITY=0.50`, `HYBRID_ALPHA=0.70`), mais `TIMEOUT_SECONDS=15`. `pytest -m live`: **2/2 passaram** (contratos reais conformes). Caso 6: `TP1_SERVICE_URL` apontado para uma porta sem serviço (falha real de conexão; `SIMULATE_FAULT` só vale com mocks).

| Caso | Saída do classificador (TP1) | Evidências (id exercício, similaridade) | Esperado | Decisão | Rubrica | Latência TP1 / TP2 (ms) | Julgamento |
|:-:|---|---|---|---|---|---|---|
| 1 | Array 0,32 | E1 667 (0,885); E2 632 (0,883); E3 3179 (0,882), **nenhuma relevante** | RESPONDER | RESPONDER | não fundamentada | 65,5 / 34,7 | inadequado |
| 2 | Math 0,22 | E1 **1217** (0,882); E2 322 (0,890); E3 518 (0,875) | RESPONDER | RESPONDER | parcial | 81,5 / 39,3 | parcial |
| 3 | Design 0,30; Two Pointers 0,25; Array 0,20 | E1 **125** (0,867); E2 844 (0,860); E3 2490 (0,862) | RESPONDER | RESPONDER | parcial | 83,0 / 20,1 | adequado |
| 4 | 15 skills (Array 0,91; Sorting 0,55; ...) | E1 1311 (0,856); E2 1636 (0,862); E3 1633 (0,859) | PEDIR_ESCLARECIMENTO | **RESPONDER** | não fundamentada | 71,2 / 38,7 | inadequado |
| 5 | Array 0,77; Graph 0,54; Heap 0,51; ... | E1 2306 (0,800); E2 620 (0,806); E3 595 (0,804) | ABSTER | **RESPONDER** | não fundamentada | 70,8 / 39,0 | inadequado |
| 6 | indisponível (`TP1:connection`, 2 tentativas) | 3243, 3244, 3123 recuperados, não exibidos | ABSTER | ABSTER | abstenção adequada | — / 32,2 | adequado |

**Acerto da decisão: 4/6** (mocks: 6/6). Rubrica: 0 fundamentadas, 2 parciais, 3 não fundamentadas, 1 abstenção adequada.
Nenhuma citação inválida no sentido do critério (c): todos os marcadores pertencem à requisição. O problema é o **conteúdo** das evidências, que a verificação programática não alcança.

### O que a rodada real revelou (e os mocks esconderam)

1. **Similaridade comprimida.** Com o `multilingual-e5-small`, *todos* os candidatos de *todos* os casos ficam entre 0,80 e 0,89, inclusive a pergunta sobre capital e receita (0,80). O limiar 0,50, calibrado com os escores fictícios dos mocks, não filtra nada; os casos 4 e 5 respondem.
2. **Busca vetorial nunca devolve lista vazia.** O sinal `SEM_CANDIDATOS`, que leva à abstenção do caso 5 com mocks, não ocorre com o TP2 real.
3. **TP1 fraco em português e sem rejeição.** O TP1 dá Array 0,32 no caso 1 e Math 0,22 no caso 2, mas Array 0,77 para a pergunta fora do domínio. Com a consulta reescrita no vocabulário do corpus ("Dado um array de inteiros ordenado, encontre dois números cuja soma seja igual a target"), o mesmo TP1 dá Array 0,99 e o TP2 traz o 167 em 1º (0,901). A entrada do caso 1 se comportou como paráfrase ("lista", "valor específico k").
4. **O híbrido piorou o caso 2.** O TP2 isolado acertava (322 em 1º, 0,890). Como o TP1 previu só `Math`, a cobertura de skills rebaixou o 322 e promoveu o 1217 (mover moedas, irrelevante) a E1; a skill `Math` ainda saiu como "confirmada" por ele. Uma predição errada do TP1 contaminou uma recuperação correta.
5. **O caso 3 foi o melhor caso real**: o 125 (Palíndromo Válido) veio em 1º e `Design`/`Array`, previstas pelo TP1 sem evidência, ficaram fora do texto, como manda a regra de composição.

### Calibração do limiar (`MIN_EVIDENCE_SIMILARITY`)

Simulação com as mesmas respostas do TP1/TP2 (casos 1–5), variando só o limiar:

| Limiar | Caso 1 | Caso 2 | Caso 3 | Caso 4 | Caso 5 |
|---|---|---|---|---|---|
| 0,50 (atual) | RESPONDER (3) | RESPONDER (3) | RESPONDER (3) | RESPONDER (3) | RESPONDER (3) |
| 0,83 | RESPONDER (3) | RESPONDER (3) | RESPONDER (3) | RESPONDER (3) | PEDIR_ESCLARECIMENTO |
| 0,865 | RESPONDER (3) | RESPONDER (3) | RESPONDER (1: só o 125) | PEDIR_ESCLARECIMENTO | PEDIR_ESCLARECIMENTO |
| 0,87 | RESPONDER (3) | RESPONDER (3) | PEDIR_ESCLARECIMENTO | PEDIR_ESCLARECIMENTO | PEDIR_ESCLARECIMENTO |

(entre parênteses, o número de evidências citáveis)

O critério da Parte B (limiar entre o menor escore no domínio e o maior dos casos 4/5) **não tem solução estável**: o melhor topo dos casos 4/5 é 0,862 e o do caso 3 é 0,867. O 0,865 acerta as decisões, mas com folga de 0,002 sobre cinco casos, e o caso 1 continua respondendo com evidências irrelevantes. Mesmo com o limiar, o caso 5 cairia em `PEDIR_ESCLARECIMENTO`, não em `ABSTER`, porque a política só abstém por `SEM_CANDIDATOS`.

Encaminhamentos (decisão da equipe; não aplicados nesta rodada):
- limiar relativo (distância do 1º para o *k*-ésimo candidato) ou normalizado por consulta, em vez de absoluto;
- **não** usar a confiança do TP1 como sinal de abstenção: nos dados reais ela é *inversa* (casos 1–3 no domínio: 0,32 / 0,22 / 0,30; casos 4–5: 0,91 / 0,77). Com `MIN_CONFIDENCE_THRESHOLD=0.60` o sistema abstería nos casos certos e responderia nos errados. Cobertura de skills > 0 também não separa (o caso 5 tem `Array` "corroborada");
- a diferença entre o 1º e o 5º candidato também não separa (0,006–0,022 em todos os casos);
- não deixar o TP1 rebaixar o 1º do TP2 quando a confiança do TP1 for baixa (caso 2): α dependente da confiança;
- ampliar a avaliação para mais que seis casos antes de fixar qualquer limiar.

## Defeitos reais encontrados durante a avaliação

| # | Defeito | Causa | Reprodução | Correção |
|---|---|---|---|---|
| D1 | `python -m app` quebrava com `TypeError: main() missing 1 required positional argument` | `app/__main__.py` importava `app.cli.main`, mas redefinia em seguida o `main(argv)` antigo do teste rápido; os testes chamavam `app.cli.main` direto e não pegavam o erro | `python -m app "qualquer consulta"` antes de `25d0039` | `__main__` só delega para a CLI; teste de regressão via subprocess (`test_python_m_app_usa_a_cli`) |
| D2 | A CLI não emitia nenhum log INFO (`service_ok`, `evidence_selected`, `request_completed`): só os WARNING de falha apareciam | o logger `tp3` só era configurado no `__main__` antigo; sem handler, o Python descarta eventos abaixo de WARNING | rodar o caso 1: zero linhas em stderr | `configure_logging()` na CLI (stderr + `LOG_FILE` opcional, `LOG_LEVEL`); teste `test_python_m_app_emite_logs_estruturados` |
| D3 | Em ABSTER com evidência disponível (caso 6), o log registrava `evidencias_citadas=[E1, E2]` e `fontes_citadas=[1091, 743]`, embora o usuário não tenha visto nenhuma resposta | `build_record` contava as citações do rascunho descartado | caso 6 antes da correção | só RESPONDER conta citações; o rascunho fica no registro com `resposta.exibida=false`; teste `test_abstencao_nao_registra_citacoes_nao_exibidas` |

| D4 | O TP1 não sobe em modo `real` a partir de `artifacts/` (risco 2(b) da Parte A, **confirmado**) | `api/model.py` carrega `artifacts/thresholds.pkl`, mas o arquivo só existe dentro de `artifacts/deploy_bundle.zip` (`{'global': 0.2}`); o Dockerfile copia `artifacts/` sem extrair o zip | subir o TP1 com `MODEL_MODE=real` usando `artifacts/` | contornado no TP3 extraindo o bundle e apontando `ARTIFACTS_DIR`. **Corrigido no TP1 em 06/12/2026:** `artifacts/thresholds.pkl` versionado (commit `3f2f958`, integrado ao `master` pelo merge [`93f98ce`](https://git.juninho.com.br/cefet-ia2/2026-2/tp-1/grupo_victor/-/commit/93f98ce452de467b42a779487618a0d562fc2edc)). Conferido subindo com `MODEL_MODE=real` sem `ARTIFACTS_DIR`: `/health` responde `mode: real` e `/predict` devolve Array 0,997 para um enunciado de Two Sum |
| D5 | Com os serviços reais, os casos ambíguo e fora do domínio recebem resposta afirmativa | limiar absoluto calibrado em escores fictícios + busca vetorial sempre devolve *k* itens (ver "Calibração") | rodada real, casos 4 e 5 | **limitação remanescente**; encaminhamentos na seção de calibração |

Riscos/limitações já registrados pela Parte A: [`contracts/contratos_tp1_tp2.md`](../contracts/contratos_tp1_tp2.md), seção 6.

## Pendências

- ~~Decisão da equipe sobre o limiar e a política (seção "Calibração").~~ Decidido: manter a configuração atual (τ = 0,50, α = 0,7). A folga de 0,865 (0,002, medida nos próprios casos) não justifica a mudança; o encaminhamento é o conjunto de avaliação maior descrito na conclusão do artigo.
- ~~Revisores (`review_status` em `six-cases.yaml`) confirmarem expectativas e julgamentos.~~ Feito em 06/12/2026: os seis casos aprovados sem alterações (1, 3 e 5 por Esther; 2 e 6 por Hugo; 4 por Evelyze), com as justificativas em `review_note`.
