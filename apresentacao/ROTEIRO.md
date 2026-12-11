# Roteiro da apresentação: a jornada do TP1 ao TP3 (10 minutos)

Segue a orientação do professor: cerca de 10 minutos, contando a **trajetória** do grupo (o que tentamos, o que deu errado, o que mudamos e como o entendimento mudou), com 6 a 8 slides e todos falando. Não é para explicar teoria nem ler slides.

**Slides:** https://claude.ai/artifact/5PaRFfK1RNTcicX5vL69sQ (8 slides, com as falas resumidas nas notas do apresentador; exporta para PowerPoint ou PDF).

**Mensagem central:** começamos achando que bastava medir bem um modelo; o laudo do TP1 mostrou que o protocolo importava mais que a métrica; no TP2 refizemos o protocolo e vimos que nenhum método domina; no TP3, os *mocks* passaram em tudo e os serviços reais mostraram que a política de abstenção não funciona com escores reais.

| Tempo | Parte | Slide | Quem fala |
|---|---|---|---|
| 0:00–1:00 | 1. Ponto de partida | 1 | Evelyze |
| 1:00–4:00 | 2. TP1: como chegamos ao modelo | 2, 3 | Evelyze (2) → Hugo (3) |
| 4:00–6:00 | 3. TP2: embeddings e recuperação | 4, 5 | Hugo (4) → Victoria (5) |
| 6:00–8:00 | 4. TP3: integração e limites | 6, 7 | Victoria (6, com a demo) → Esther (7) |
| 8:00–10:00 | 5. Fechamento e papéis | 8 | Esther, depois cada um fala do próprio papel |

As falas têm cerca de 120 palavras por minuto. Ensaiem com cronômetro; se passar do tempo, cortem as frases marcadas com *(cortável)*. Os trechos entre colchetes dependem da memória do grupo: ajustem antes de ensaiar.

---

## Parte 1 — Ponto de partida (Evelyze, 1 min) · Slide 1

**Slide 1:** título, os quatro nomes e uma linha por TP: TP1 classificador de skills → TP2 recuperação e comparação → TP3 assistente que cita e pode se abster.

> A proposta era recomendar skills para enunciados de programação. Começamos o TP1 tratando isso como um problema de modelo: escolher uma arquitetura, treinar e medir F1. A nossa expectativa era que uma rede neural sobre TF-IDF bastaria, e que o principal trabalho seria ganhar métrica.
>
> O que vamos contar é como essa visão mudou. No TP1 aprendemos, pelo laudo, que o protocolo de avaliação vale mais que o número final. No TP2 refizemos o protocolo e descobrimos que classificação e recuperação erram de jeitos diferentes. E no TP3, ao juntar as duas peças, descobrimos que os testes com *mocks* passavam em tudo e os serviços reais não.

---

## Parte 2 — TP1: como chegamos ao modelo (3 min) · Slides 2 e 3

**Slide 2: baseline × rede (teste do TP1, 283 enunciados).**

| | *Baseline* TF-IDF + regressão logística | Rede, limiar 0,5 | Rede, limiar 0,20 (calibrado na validação) |
|---|---|---|---|
| F1 macro | 0,233 | 0,352 | **0,468** |
| F1 micro | 0,507 | **0,585** | 0,571 |
| Revocação macro | 0,192 | 0,319 | **0,554** |
| Skills com F1 = 0 | 14 de 25 | — | 1 de 25 (Enumeration) |

Fonte: `artifacts/avaliacao_final.json` e `neural_metrics.json` do TP1. A linha "F1 = 0" da rede com limiar 0,5 não foi registrada.

**Evelyze (dados, ~50 s):**

> Os dados eram os enunciados do LeetCode em português, com várias skills por exercício. Ficamos com as 25 skills mais frequentes, vetorizamos com TF-IDF de unigramas e bigramas e dividimos em treino, validação e teste com estratificação iterativa, que é a adequada para multi-rótulo: 2.264, 283 e 283 enunciados.
>
> O problema central apareceu cedo: as skills são muito desbalanceadas. Array e String aparecem em quase tudo; Backtracking ou Prefix Sum, em poucos exercícios.

**Evelyze (modelagem, ~1 min 30 s):**

> O ponto de partida foi um *baseline* linear, TF-IDF com regressão logística, um classificador por skill. O F1 micro parecia razoável, 0,51, mas o macro era 0,23: o *baseline* tinha F1 zero em 14 das 25 skills. Ele só acertava as frequentes.
>
> Fizemos duas mudanças. Primeiro, uma rede densa com pesos por classe, para compensar o desbalanceamento. Segundo, o limiar de decisão. Com o limiar padrão de 0,5, a rede já subia o F1 macro para 0,35. Calibrando o limiar na **validação**, chegamos a 0,20, e no teste o F1 macro foi para 0,47. O custo foi precisão: o F1 micro caiu um pouco, de 0,585 para 0,571. Trocamos precisão por revocação nas skills raras, de propósito.
>
> Para separar treino de generalização, usamos parada antecipada pela perda na validação, que parou na época 21, e só olhamos o teste no fim. *(cortável)* Uma ressalva: do *baseline* para a rede mudaram várias coisas ao mesmo tempo, então não é uma comparação controlada de uma mudança só. A comparação controlada é a do limiar, com a mesma rede.
>
> O erro que ficou: skills de técnica, que não aparecem nas palavras do enunciado, como Greedy e Heap, continuaram com F1 baixo.

**Slide 3: o que o laudo do TP1 mostrou.** Três itens: (1) código da divisão com ordem de índices suspeita; (2) a API não subia: `thresholds.pkl` não foi entregue; (3) a análise final citava métricas simuladas (F1 ≈ 0,70) que não batiam com os artefatos.

**Hugo (laudo, ~40 s):**

> E aí veio o laudo, que foi a parte mais instrutiva. A API do TP1 não subia em modo real: ela exigia um arquivo de limiares que só existia dentro de um zip, e os nossos testes só cobriam o modo *mock*. A análise final citava números simulados que não batiam com os artefatos. E o código da divisão dos dados tinha uma ordem suspeita, que punha em dúvida as próprias métricas.
>
> A lição foi que um número só vale com o protocolo que o produziu. Isso definiu o TP2.

---

## Parte 3 — TP2: o que mudou com embeddings e recuperação (2 min) · Slides 4 e 5

**Slide 4: protocolo refeito e resultado por faixa de frequência (teste do TP2, 414 consultas fora do índice).**

| F1 micro por faixa | Supervisionado | Recuperação | Híbrido |
|---|---|---|---|
| Frequentes (≥ 100 no treino) | 0,600 | 0,611 | 0,615 |
| Médias (20–99) | 0,310 | 0,400 | 0,420 |
| Raras (≤ 19) | 0,000 | **0,217** | 0,140 |
| **Geral** | 0,548 | 0,570 | 0,580 |

Fonte: `docs/artigo.md` do TP2 (experimento `final-001`, parâmetros congelados na validação).

**Hugo (recuperação, ~1 min):**

> No TP2, primeiro corrigimos o protocolo. Dividimos os dados antes de qualquer indexação, com semente fixa e agrupando quase-duplicatas, e o índice ChromaDB só tem os 1.939 exercícios de treino: validação e teste entram apenas como consulta, e um teste automatizado garante isso. Retreinamos o classificador do TP1 nessa divisão, porque o artefato original tinha visto boa parte do nosso teste e o TF-IDF tinha sido ajustado no corpus inteiro.
>
> Escolhemos o `multilingual-e5-small` pelas restrições do projeto: texto em português, rodar em CPU e sem chave, sem mandar dados para fora. Não o comparamos com outro modelo. *(cortável)* Fixamos um contrato de *embedding*: modelo, dimensão, prefixos e normalização. A recuperação pega os vizinhos mais próximos e herda as skills deles.
>
> O resultado: nas skills frequentes os três métodos empatam. A diferença está nas raras, em que o supervisionado tem zero, porque o vocabulário de 25 skills não as contém, e a recuperação chega a 0,22.

**Slide 5: uma consulta em que os métodos discordaram.** #1045 "Clientes que Compraram Todos os Produtos" (SQL): o supervisionado não prevê nada; a recuperação traz cinco exercícios de banco de dados e acerta. Ao lado: #1487 "Tornando Nomes de Arquivos Únicos", em que o supervisionado acerta e a recuperação erra.

**Victoria (híbrido, ~1 min):**

> Um exemplo concreto: neste problema de SQL, o supervisionado não diz nada, porque Database não está entre as 25 skills. A recuperação traz cinco exercícios de SQL e acerta. Isso aconteceu nas 13 consultas de SQL do teste.
>
> Mas não é sempre assim. Neste outro, de nomes de arquivos, o supervisionado acerta pelas palavras "nomes" e "únicos", e a recuperação traz vizinhos que só compartilham vocabulário genérico.
>
> O híbrido, que a Esther montou, combina os dois escores com peso ajustado na validação. Ele teve o maior F1, mas só 0,01 acima da recuperação, numa única divisão, sem intervalo de confiança; e nas raras ficou abaixo dela. Concluímos que o híbrido ajuda quando os erros dos componentes são complementares e atrapalha quando são correlacionados. Nenhum método foi superior em tudo.

---

## Parte 4 — TP3: integração e limites (2 min) · Slides 6 e 7

**Slide 6: arquitetura** (Figura 1 do artigo, `artigo/figuras/arquitetura.png`).

**Victoria (integração, ~30 s):**

> No TP3 integramos os dois serviços só por HTTP. Os clientes transformam qualquer problema em erro tipado: *timeout*, indisponível, rejeição ou resposta fora do contrato. A primeira dificuldade foi conhecida: o TP1 não subia em modo real, pelo mesmo arquivo de limiares do laudo. *(cortável)* Contornamos extraindo o pacote e depois corrigimos no repositório do TP1.

**Victoria (demo ao vivo, serviços reais, ~50 s):** rodar o caso 3 (comando em "Demo"). Avisar em voz alta: **"serviços reais, rodando localmente"**.

> Esta consulta não usa jargão: não diz "palíndromo". O TP1 prevê Two Pointers; o TP2 traz Palíndromo Válido em primeiro. Cada evidência ganha um marcador, E1 a E3, que vale só nesta requisição, e o verificador rejeita a resposta se algum marcador não existir ou se alguma afirmação ficar sem citação. A resposta é montada por *template*, sem LLM: assim, cada citação é verificável por programa e a consulta não sai da máquina. *(cortável)* Das skills previstas, só aparece Two Pointers, porque é a única que alguma evidência confirma.

**Slide 7: seis casos, *mocks* × serviços reais** (versão reduzida da Tabela 1 do artigo: caso, decisão esperada, decisão com *mocks*, decisão real) e, ao lado, a captura do caso 6 (TP1 fora do ar → `ABSTER`), identificada como **saída registrada**.

**Esther (abstenção e limite, ~40 s):**

> Quando o TP1 cai, o sistema não inventa skills: mostra "indisponível" e se abstém, explicando o motivo. *(aponte a captura)*
>
> Agora o resultado que mais nos ensinou. Fixamos seis casos antes de rodar. Com *mocks*, as seis decisões saíram certas. Com os serviços reais, quatro: "quero ordenar os dados" e "capital da França e receita de bolo" foram **respondidos**, com tabelas SQL como evidência. As similaridades reais ficaram todas entre 0,80 e 0,89, então o limiar de 0,50, que calibramos com escores fictícios dos *mocks*, não filtra nada. E os marcadores estavam todos válidos: citação válida não é resposta fundamentada.

---

## Parte 5 — Fechamento (2 min) · Slide 8

**Slide 8:** quatro perguntas da orientação, uma linha cada, e a tabela de papéis.

**Esther (aprendizados, ~1 min):**

> A principal mudança no nosso entendimento: métrica de rótulo não mede a qualidade da resposta, e um sistema só está avaliado quando roda com os componentes reais. No TP1 confiamos no número sem olhar o protocolo; no TP3 confiamos nos *mocks* sem olhar os escores reais. É o mesmo erro, em outra escala.
>
> Se começássemos de novo: entregaríamos o TP1 com a API testada em modo real e o TF-IDF ajustado só no treino, e no TP3 calibraríamos os limiares com os serviços reais desde o início, não com *mocks*.
>
> O que impede o uso real hoje: o sistema responde a perguntas ambíguas e fora do domínio com evidência irrelevante. Testamos subir o limiar para 0,865: corrigiria os dois casos, mas com folga de 0,002, medida nos próprios casos. Não mudamos, para não ajustar ao teste.
>
> O próximo experimento: um conjunto com dezenas de consultas no domínio, ambíguas e fora dele, escritas por quem não conhece o corpus, para calibrar um verificador de relevância entre consulta e evidência. Hoje nenhum sinal que temos separa esses casos, nem a similaridade, nem a confiança do TP1, que foi mais alta justamente fora do domínio.

**Papéis (~1 min, cada um fala por si, ~15 s):**

| Integrante | TP1 | TP2 | TP3 |
|---|---|---|---|
| Evelyze | dados e NLP: carga, vetorização, divisão | dados e protocolo: limpeza, proveniência, divisão, *golden set*, verificação anti-vazamento | recuperação e evidência: ordenação híbrida, citações `[E#]`, verificação |
| Hugo | modelagem e avaliação: rede Keras, limiar, métricas | recuperação: contrato de *embedding*, índice ChromaDB, `GET /search` | interface e abstenção: CLI, política de decisão, mensagens de degradação |
| Esther | DevOps, testes e documentação: Docker, CI, análise final | integração do TP1 e recomendador híbrido | contratos: clientes HTTP, erros tipados, *mocks*, testes de contrato |
| Victoria | API e contratos: FastAPI, `/predict` | qualidade e comunicação: Docker, CI, retreino do TP1, execução do experimento, relatório | avaliação e artigo: seis casos, observabilidade, rodada real, artigo SBC |

Fontes: README e laudo do TP1, README do TP2, README do TP3. Cada um diz, em uma frase, o que fez e como isso entrou no resultado coletivo. Exemplo: "No TP3 eu fiz a avaliação dos seis casos; foi a rodada real que mostrou a falha da abstenção."

---

## Demo

Antes de começar (5 minutos antes):

1. Subir o TP1 na porta 8001 e o TP2 na 8002 (ver "Subir os serviços").
2. Em um terminal na raiz do repositório. Usem **`127.0.0.1`, não `localhost`**: no Windows, `localhost` acrescentou cerca de 2 s a cada chamada nos testes de 06/12.

   ```powershell
   $env:PYTHONIOENCODING="utf-8"; $env:USE_MOCK_SERVICES="false"
   $env:TP1_MODE="repo"; $env:TP2_MODE="search"
   $env:TP1_SERVICE_URL="http://127.0.0.1:8001"; $env:TP2_SERVICE_URL="http://127.0.0.1:8002"
   $env:LOG_LEVEL="WARNING"
   ```

3. Rodar a consulta da demo uma vez, para o primeiro carregamento não acontecer na frente da turma. Aumentar a fonte do terminal.

Demo (Parte 4):

```powershell
python -m app "Como descobrir se uma frase lida de trás para frente continua com as mesmas letras?"
```

Saída esperada: skills Design, Two Pointers e Array; E1 = Palíndromo Válido (125), E2 = Comparação de Strings com Backspace (844), E3 = Frase Circular (2490); decisão `RESPONDER`. O caso 6 (TP1 fora do ar) entra no slide como captura; para rodá-lo ao vivo, aponte `TP1_SERVICE_URL` para `http://127.0.0.1:8999`.

Depois: cada consulta acrescenta linhas em `evaluation/runs/registros.jsonl`. Descartem as do ensaio e da demo com `git checkout -- evaluation/runs/registros.jsonl`.

## Contingência

Se a demo travar, **não consertem ao vivo**: mostrem a captura, digam que é saída registrada e sigam.

| Arquivo em `apresentacao/contingencia/` | Uso |
|---|---|
| `demo1-caso3-real.txt` (+ `.log.jsonl`) | substitui a demo da Parte 4 |
| `demo2-caso6-falha-tp1.txt` (+ `.log.jsonl`) | captura do slide 7 (TP1 fora do ar) |
| `demo3-caso5-fora-do-dominio.txt` | caso 5 respondido com serviços reais |
| `demo3-caso5-mocks.txt` | o mesmo caso com *mocks*, em que o sistema se abstém |

Capturas feitas em 06/12/2026 com os serviços reais locais.

---

## Perguntas prováveis

| Pergunta | Resposta curta |
|---|---|
| O laudo apontou a divisão do TP1 invertida. Os números do TP1 valem? | Os tamanhos finais foram 2.264/283/283, mas o TF-IDF foi ajustado no corpus inteiro antes da divisão. Por isso, no TP2, retreinamos o classificador na divisão nova; as comparações do TP2 não usam o artefato original. |
| Por que limiar 0,20 se o F1 micro caiu? | O critério foi F1 macro na validação: queríamos as skills raras. O micro caiu 0,014 e o macro subiu 0,116. |
| Por que não usar LLM? | Resposta por *template* deixa cada citação verificável por programa e mantém a consulta local. O problema que encontramos (decidir quando abster) não seria resolvido por um gerador. |
| Por que não usar a confiança do TP1 para abster? | Nos dados reais ela foi inversa ao necessário: 0,22–0,32 nos casos no domínio, 0,77–0,91 nos casos ambíguo e fora do domínio. |
| Por que não mudaram o limiar depois da rodada real? | A folga de 0,865 era 0,002, nos mesmos casos avaliados: seria ajustar ao teste. |
| O híbrido do TP2 é melhor? | Teve o maior F1, mas 0,01 acima da recuperação, numa divisão só; nas raras, ficou abaixo. No TP3, piorou a ordem no caso 2. |

## Subir os serviços

Os repositórios do TP1 e do TP2 ficam ao lado deste, na pasta de downloads.

**TP1 (porta 8001).** Desde a correção do defeito D4 (merge `93f98ce` no `master` do TP1), o `artifacts/thresholds.pkl` está versionado e o TP1 sobe direto do repositório. Usem um clone atualizado do TP1, não a cópia antiga da pasta de downloads, que ainda não tem o arquivo:

```powershell
$env:MODEL_MODE="real"
python -m uvicorn api.main:app --host 127.0.0.1 --port 8001
```

Para conferir: `GET http://127.0.0.1:8001/health` deve responder `"mode": "real"`.

**TP2 (porta 8002)**, no ambiente Python do TP2:

```powershell
$env:PYTHONPATH=".;src"; $env:HF_HUB_OFFLINE="1"; $env:ANONYMIZED_TELEMETRY="False"
python -m uvicorn api.main:app --host 127.0.0.1 --port 8002
```
