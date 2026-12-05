# 🚀 TP3: Dossiê de Integração TP1-TP2 e Assistente RAG Fundamentado
### Equipe: grupo_victor (`grupo_victor`)
**Disciplina:** Inteligência Artificial II — CEFET-MG (2026/2)  
**Professor:** Prof. Aléssio Miranda Júnior  
**Repositório Oficial:** [grupo_victor](https://git.juninho.com.br/cefet-ia2/2026-2/tp-3/grupo_victor)

---

## 👥 Integrantes da Equipe & Papéis

| Integrante | GitLab | Papel no Projeto (~15h cada) |
| :--- | :--- | :--- |
| Victor Magione | `@vicmagione` | *Definir papel (A, B, C ou D)* |
| Evelyze Pinheiro dos Reis | `@evelyze` | *Definir papel (A, B, C ou D)* |
| Esther Magalhães | `@esthermagalhaes` | *A* |
| Hugo Vicente | `@hugovicente` | *Definir papel (A, B, C ou D)* |

> **Distribuição recomendada de 4 papéis (~15h por estudante, total de 60h da equipe):**
> 1. **Pessoa A — Integrador de Contratos:** Clientes HTTP para TP1 e TP2, parametrização externa (`.env`), suporte a *mocks* e testes de contrato automatizados.
> 2. **Pessoa B — Recuperação e Evidência:** Consulta híbrida, formatação e rastreabilidade de fontes, verificação programática de citações `[E1]`, `[E2]`.
> 3. **Pessoa C — Experiência e Abstenção:** Interface (CLI ou UI simples), mensagens de degradação graciosa, desenho e testes da política de abstenção.
> 4. **Pessoa D — Avaliação e Artigo:** Protocolo de avaliação dos **seis casos obrigatórios**, observabilidade estruturada, métricas herdadas e consolidação do artigo SBC (4 a 6 páginas).

---

## 🎯 Escopo e Arquitetura do TP3

O TP3 consolida o que a equipe construiu no **TP1** (Classificador de Skills) e no **TP2** (Retrieval Híbrido).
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
| **Integrador TP3** (orquestração) | CLI/UI — *a definir pela Pessoa C* | `{"query": str}` | `{"decision", "answer", "citations"}` | mensagem degradada a partir do `ServiceError` | — | Pessoas B e C |

### Clientes, modos e mocks (Parte A)

Os clientes aceitam três formatos de TP1 (`TP1_MODE`: `standalone`, `repo`, `embedded`) e dois de TP2 (`TP2_MODE`: `generic`, `search`);
a tabela completa (endpoint, método, entrada, saída, erros, timeout, responsável) está em
[`contracts/contratos_tp1_tp2.md`](contracts/contratos_tp1_tp2.md). **Mocks:** com `USE_MOCK_SERVICES=true` nenhum serviço real é chamado;
os logs levam `"mock": true` e as respostas simuladas levam `"_mock": true`. Detalhes de uso em [`PARTE_A.md`](PARTE_A.md).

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
git clone https://git.juninho.com.br/cefet-ia2/2026-2/tp-3/grupo_victor.git
cd grupo_victor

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
