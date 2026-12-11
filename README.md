# 🚀 skillcite — Assistente RAG Fundamentado para Skills de Programação

**skillcite** recebe um enunciado de programação, classifica as *skills* envolvidas, recupera exercícios semelhantes
do corpus WOKDEX/LeetCode e responde **citando as evidências** (`[E1]`, `[E2]`, ...). Quando a consulta é ambígua,
fora do domínio ou sem suporte nas fontes, o assistente **se abstém** em vez de inventar.

O projeto foi desenvolvido como TP3 (Dossiê de Integração TP1-TP2) pela **Equipe Vermelha**.

**Disciplina:** Inteligência Artificial II — CEFET-MG (2026/2)  
**Professor:** Prof. Aléssio Miranda Júnior  
**Repositório original da disciplina:** [grupo_victor](https://git.juninho.com.br/cefet-ia2/2026-2/tp-3/grupo_victor)

**Trabalhos anteriores:** o código-fonte do TP1 (classificador de skills) e do TP2 (recuperação híbrida),
que o skillcite integra por HTTP, está em [`tps_anteriores/`](tps_anteriores/).

---

## 👥 Integrantes da Equipe & Papéis

| Integrante | GitLab | Papel no Projeto (~15h cada) |
| :--- | :--- | :--- |
| Victoria Melissa | `@vicmagione` | **D — Avaliação e Artigo** |
| Evelyze Pinheiro dos Reis | `@evelyze` | **B — Recuperação e Evidência** |
| Esther Magalhães | `@esthermagalhaes` | **A — Integrador de Contratos** |
| Hugo Vicente | `@hugovicente` | **C — Experiência e Abstenção** |

> **Distribuição recomendada de 4 papéis (~15h por estudante, total de 60h da equipe):**
> 1. **Pessoa A — Integrador de Contratos:** Clientes HTTP para TP1 e TP2, parametrização externa (`.env`), suporte a *mocks* e testes de contrato automatizados.
> 2. **Pessoa B — Recuperação e Evidência:** Consulta híbrida, formatação e rastreabilidade de fontes, verificação programática de citações `[E1]`, `[E2]`.
> 3. **Pessoa C — Experiência e Abstenção:** Interface (CLI ou UI simples), mensagens de degradação graciosa, desenho e testes da política de abstenção.
> 4. **Pessoa D — Avaliação e Artigo:** Protocolo de avaliação dos **seis casos obrigatórios**, observabilidade estruturada, métricas herdadas e consolidação do artigo SBC (4 a 6 páginas).

---

## 🎯 Escopo e Arquitetura

O skillcite consolida o que a equipe construiu no **TP1** (Classificador de Skills) e no **TP2** (Retrieval Híbrido).
O objetivo é integrar os dois serviços e entregar um **Assistente RAG Fundamentado**:
- Para um enunciado ou consulta, apresenta a classificação de skills;
- Recupera as evidências do corpus WOKDEX/LeetCode;
- Produz uma resposta rastreável com citações explícitas;
- Aplica uma política rigorosa de **abstenção** para consultas ambíguas ou sem suporte.

::: note
**O que NÃO é requisito do TP3:** Não são exigidos LangChain, LlamaIndex, loop autônomo multiagente ou tool calling complexo. Uma LLM (local via Ollama, API externa gratuita como Gemini/Groq ou implementação determinística com templates) pode ser usada exclusivamente na síntese final.
:::

---

## 🔌 Tabela de Contratos de Integração

Contratos dos serviços **reais** da equipe (o integrador fala com eles só por HTTP, sem importar código do TP1/TP2).
URLs, modos e timeout vêm do `.env`. Os formatos do esqueleto (`standalone`/`generic`), usados por padrão pelos mocks,
e o detalhamento completo estão em [`contracts/contratos_tp1_tp2.md`](contracts/contratos_tp1_tp2.md).

| Componente | Método e endpoint | Entrada | Saída (200) | Códigos de erro | Timeout | Responsável |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TP1** classificador (`TP1_MODE=repo`) | `POST /predict` | `{"enunciado": str}` | `{"skills": [{"skill", "confidence" 0..1}], "model_version", "input_length"}` | 422 (enunciado vazio/inválido); 5xx | `TIMEOUT_SECONDS` = 5 s, `MAX_RETRIES` = 1 | repositório do TP1 |
| **TP1** embutido no TP2 (`TP1_MODE=embedded`) | `POST /skills/recommend` | `{"query": str, "top_n": int}` | `methods.supervised_tp1.skills = [{"name", "score", "above_threshold"}]` | 400 `{detail:{code,message}}`; 503 `SERVICE_UNAVAILABLE` | idem | repositório do TP2 |
| **TP2** recuperação (`TP2_MODE=search`) | `GET /search?q=&k=` | `q` não vazio, `k` 1..20 | `{"results": [{exercise_id, title_pt, similarity_score, skills, snippet, difficulty}], "embedding_contract_version"}` | 400 `INVALID_QUERY`; 422 (`k` inválido); 5xx | idem | repositório do TP2 |
| **Clientes TP3** (`app/clients/`) | — | consulta do usuário | `Classification`, `RetrievalResult` (evidências `E1..En`) | `ServiceTimeout`, `ServiceUnavailable` (conexão/5xx), `ServiceRejected` (4xx), `ContractViolation` (200 fora do contrato) | idem | Pessoa A |
| **Integrador TP3** (orquestração) | CLI: `python -m app [--json] "consulta"` | consulta em texto (argumento ou stdin) | `{"request_id", "decision", "justification", "skills", "evidences", "answer", "errors", "compare"}` | mensagem degradada a partir do `ServiceError`; exit 0 RESPONDER, 1 ABSTER/esclarecimento, 2 entrada inválida | — | Pessoas B e C |

### Clientes, modos e mocks (Parte A)

Os clientes aceitam três formatos de TP1 (`TP1_MODE`: `standalone`, `repo`, `embedded`) e dois de TP2 (`TP2_MODE`: `generic`, `search`);
a tabela completa (endpoint, método, entrada, saída, erros, timeout, responsável) está em
[`contracts/contratos_tp1_tp2.md`](contracts/contratos_tp1_tp2.md). **Mocks:** com `USE_MOCK_SERVICES=true` nenhum serviço real é chamado;
os logs levam `"mock": true` e as respostas simuladas levam `"_mock": true`. Detalhes de uso em [`PARTE_A.md`](PARTE_A.md).

---

## 🗺️ Fluxo de Dados

Caminho de uma consulta pela CLI (`python -m app "..."`). Linhas tracejadas = dados gravados; o texto entre parênteses diz **se a consulta do usuário vai junto**.

```mermaid
flowchart LR
    U(["Usuário<br/>consulta em texto"]) -->|argumento ou stdin| CLI["CLI TP3<br/>app/cli.py"]

    subgraph TP3["Integrador TP3 (processo local)"]
        CLI --> HYB["Recuperação híbrida<br/>app/evidence/hybrid.py<br/>k=5, limiar 0,50, α=0,7"]
        HYB --> ANS["Resposta por template<br/>citações E1..E3<br/>app/evidence/answer.py"]
        ANS --> VER["Verificação de citações<br/>app/evidence/citations.py"]
        VER --> POL["Política de decisão<br/>app/decision/policy.py"]
        POL --> TRC["Registro + observabilidade<br/>app/evidence/trace.py"]
    end

    HYB -->|"POST /predict {enunciado}<br/>+ X-Request-ID"| TP1["TP1 Classificador<br/>FastAPI + Keras<br/>:8001"]
    TP1 -->|"skills + confidence"| HYB
    HYB -->|"GET /search?q=consulta&k=5<br/>+ X-Request-ID"| TP2["TP2 Recuperação<br/>FastAPI + e5-small<br/>:8002"]
    TP2 <-->|embedding da consulta| CH[("ChromaDB<br/>1939 exercícios de treino")]
    TP2 -->|"exercise_id, title_pt,<br/>similarity, skills, snippet"| HYB

    POL -->|"stdout: skills, evidências,<br/>resposta citada ou abstenção, request_id"| U

    TRC -.->|"eventos JSON (sem a consulta)"| LOG[("stderr / LOG_FILE<br/>logger tp3")]
    TRC -.->|"registro completo (COM a consulta)"| REG[("evaluation/runs/<br/>registros.jsonl")]
    TP2 -.->|"access log do uvicorn<br/>(COM a consulta na URL)"| TP2LOG[("stdout do TP2 /<br/>docker logs")]
    TP1 -.->|"access log: só 'POST /predict'<br/>(sem o corpo)"| TP1LOG[("stdout do TP1 /<br/>docker logs")]
```

Na falha de um serviço (timeout, conexão, 4xx/5xx, violação de contrato), o cliente levanta `ServiceError`, o evento `service_error`/`service_failed` vai para o log e a política decide `ABSTER` sem inventar a saída do componente ausente (caso 6). Com `USE_MOCK_SERVICES=true`, TP1 e TP2 são substituídos por `httpx.MockTransport` dentro do processo e nenhuma requisição sai da máquina.

---

## 🔐 Dados, PII, Retenção e Provedores

### PII

| Onde | Há PII? | Tratamento |
|---|---|---|
| **Consulta do usuário** | Pode haver: é texto livre, e nada impede alguém de digitar nome, e-mail ou um trecho de código com dados. O sistema foi feito para enunciados de programação. | **Não há filtragem ou anonimização automática** (limitação declarada). Minimização: a consulta não entra nos logs `tp3`; vai só aos serviços locais TP1/TP2 e ao registro de avaliação. Orientação de uso: não digitar dados pessoais. |
| **Corpus (TP2)** | Não. São enunciados públicos do LeetCode traduzidos (`data/processed/corpus.jsonl`); os problemas de SQL usam tabelas fictícias. | — |
| **Logs `tp3`** | Não. Levam `request_id` aleatório, horário, versões, latências, contagens, decisão, códigos de erro e ids de exercício. | A consulta, o corpo das respostas, chaves e tokens **não** são registrados; o logger do `httpx`, que gravaria a URL `GET /search?q=...`, fica em `WARNING`. |
| **Registro de avaliação** (`evaluation/runs/registros.jsonl`) | Contém a **consulta exata**, por exigência do enunciado ("pergunta exatamente como recebida"). | Os arquivos versionados no repositório contêm só as seis entradas fixas de `six-cases.yaml`, sem PII. |
| **Access log do TP2** | Contém a **consulta na URL** (`GET /search?q=...`), gravada pelo uvicorn a cada chamada (verificado na rodada real). | Fora do controle do TP3. Recomendação ao TP2: `uvicorn --no-access-log` ou trocar a busca para `POST` com corpo. |
| **Access log do TP1** | Não: registra só `POST /predict`, sem o corpo. | — |

### Retenção

| Dado | Local | Prazo |
|---|---|---|
| Eventos `tp3` | stderr do processo (efêmero); se `LOG_FILE` estiver definido, arquivo local em modo append | stderr: até o fim da execução. `LOG_FILE`: sem rotação automática; apagar ao fim da avaliação. Os arquivos de `evaluation/runs/logs/` são versionados como evidência do TP3. |
| Registros de avaliação | `evaluation/runs/registros.jsonl` (append, local) | Os registros dos seis casos ficam versionados como evidência até o fim da disciplina. Execuções ad hoc acrescentam linhas a esse arquivo: **não devem ser commitadas** (limpar com `git checkout evaluation/runs/registros.jsonl`). |
| Saída da CLI | stdout do terminal do usuário | Não é persistida pelo TP3. |
| Access logs TP1/TP2 | stdout do servidor ou `docker logs` | Enquanto o processo/container existir; apagados com `docker rm`. |
| Índice vetorial | `chroma_db/` (volume `chroma_data` do TP2) | Só o corpus público; recriado com `REBUILD_INDEX=1`. |

### Componentes e provedores

| Componente | Local ou hospedado | Finalidade | Dados enviados | Custo/limite | Alternativa |
|---|---|---|---|---|---|
| Integrador TP3 (CLI) | Local | Orquestração, política, citações | — | — | — |
| TP1 classificador | Local (`:8001`, container ou uvicorn) | Prever skills | Consulta (`enunciado`) | Sem custo | Mock (`USE_MOCK_SERVICES=true`) |
| TP2 recuperação + ChromaDB | Local (`:8002`) | Buscar exercícios semelhantes | Consulta (`q`) | Sem custo | Mock |
| Modelo `intfloat/multilingual-e5-small` | Baixado do **Hugging Face Hub** na construção da imagem ou na primeira indexação; executado localmente | Embeddings | Apenas o download do modelo; **nenhuma consulta ou documento** | Gratuito | Imagem Docker já traz o modelo (`HF_HUB_OFFLINE=1`) |
| Telemetria do ChromaDB | Hospedado (Chroma) | Métricas anônimas de uso da biblioteca | Eventos anônimos de uso; segundo a documentação do Chroma, sem documentos nem consultas | — | **Ativada por padrão** (`anonymized_telemetry=True`) e não desativada no TP2. Recomendação: `ANONYMIZED_TELEMETRY=False` no ambiente do TP2. |
| LLM gerativa | **Nenhuma em uso** | — | — | — | `LLM_PROVIDER` aceita `ollama`/`gemini`/`groq`, mas a CLI não liga nenhum gerador: toda resposta sai do template determinístico (`origem_resposta: "template"` nos logs). Ligar um provedor hospedado enviaria a consulta e os trechos no prompt (`build_generation_prompt`) e exige nova decisão documentada aqui. |
| GitLab CI (`.gitlab-ci.yml`) | Hospedado (runner do GitLab) | Rodar os testes | Código e fixtures; testes só com mocks (`USE_MOCK_SERVICES=true`) | Cota do runner | `pytest` local |

**Decisão da equipe:** todos os componentes do caminho de execução rodam localmente. Nenhum provedor hospedado recebe a consulta do usuário. O único dado pessoal possível é a própria consulta, que não é anonimizada. Por isso ela fica fora dos logs operacionais e só é gravada no registro de avaliação, que vai para o repositório apenas com as seis entradas fixas.

---

## 🧪 Avaliação Experimental: Seis Casos Obrigatórios

O repositório e o artigo devem conter a avaliação formal dos seis casos definidos no arquivo `evaluation/six-cases.yaml`:

| Caso | Tipo de Entrada | Comportamento Esperado |
| :---: | :--- | :--- |
| **1** | No domínio, direto | Skills e evidências coerentes; resposta com citações válidas `[E1]`. |
| **2** | No domínio, estratégia distinta | Comparação transparente entre Classificador, Retrieval e Híbrido. |
| **3** | Vocabulário diferente / Paráfrase | Recuperação robusta ou abstenção explicada, sem alucinação de fontes. |
| **4** | Entrada ambígua | Pedido de esclarecimento ou resposta estritamente condicionada e citada. |
| **5** | Fora do domínio (OOD) | Abstenção segura imediata, sem inventar skills ou documentos. |
| **6** | Falha de serviço / Timeout | Degradação graciosa, logs de erro e mensagem compreensível ao usuário. |

---

## 🚀 Como Executar o Projeto

```bash
# 1. Clonar repositório
git clone https://github.com/VicMagione/skillcite.git
cd skillcite

# 2. Configurar variáveis de ambiente
cp .env.example .env

# 3. Executar testes de contrato e integração
pytest tests/
```

---

## 📅 Cronograma e Entregas

* **18/11/2026:** Alerta Técnico de Risco (não avaliativo) — Contratos e mocks verificados.
* **25/11/2026:** Oficina presencial de Integração & 6 Casos do TP3.
* **26/11/2026:** Entrega Final no GitLab.
* **30/11 e 02/12/2026:** Apresentações e Defesa Técnica da Equipe (6 minutos).

---

## 📑 Diretrizes Oficiais da Disciplina
- [Especificação Completa do TP3](https://alessiojr.com/disciplines/ia2/trabalho/tp3.html)
- [Plano de Ensino 2026/2](https://alessiojr.com/disciplines/ia2/planodeensino/2026-2/)
