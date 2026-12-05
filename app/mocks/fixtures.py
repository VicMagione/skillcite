"""Dados determinísticos dos mocks, cobrindo os seis casos obrigatórios.

Seguem os contratos de contratos_tp1_tp2.md (modos standalone/generic) e, nos modos embedded/search,
o formato REAL do serviço do TP2. Cada regra = (palavras-chave, resposta). A primeira que casar vence.

IDENTIFICAÇÃO: tudo aqui é MOCK. Os clientes marcam `mock=true` nos logs; as respostas no formato real
levam `"_mock": true` e o aviso "MOCK: ..." em `warnings`. Nunca use estes números em avaliação.
"""
from __future__ import annotations

import unicodedata


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


# ---- TP1: classificador -----------------------------------------------------
TP1_RULES: list[tuple[tuple[str, ...], dict]] = [
    # Caso 1
    (("dois numeros", "somam", "soma"),
     {"skills": ["Array", "Two Pointers", "Binary Search"],
      "scores": {"Array": 0.94, "Two Pointers": 0.86, "Binary Search": 0.71}}),
    # Caso 2
    (("moedas", "troco"),
     {"skills": ["Dynamic Programming", "Greedy"],
      "scores": {"Dynamic Programming": 0.91, "Greedy": 0.64}}),
    # Caso 3 (paráfrase)
    (("de tras para frente", "mesmas letras", "palindromo"),
     {"skills": ["String", "Two Pointers"],
      "scores": {"String": 0.82, "Two Pointers": 0.66}}),
    # Caso 6
    (("grafo", "caminho"),
     {"skills": ["Graph", "Breadth-First Search"],
      "scores": {"Graph": 0.90, "Breadth-First Search": 0.78}}),
    # Caso 4 (ambíguo: scores baixos e sem margem)
    (("ordenar",),
     {"skills": ["Sorting", "Array"], "scores": {"Sorting": 0.41, "Array": 0.38}}),
]
TP1_DEFAULT = {"skills": [], "scores": {}}  # Caso 5 (OOD)

# ---- TP2: retrieval ---------------------------------------------------------
# `snippet`: resumo FICTÍCIO (escrito para o mock, não é texto do corpus WOKDEX). Só o modo `search` o envia,
# como o /search real; o modo `generic` do esqueleto o omite.
TP2_RULES: list[tuple[tuple[str, ...], list[dict]]] = [
    (("dois numeros", "somam", "soma"), [
        {"id": 167, "title": "Two Sum II - Input Array Is Sorted", "score": 0.93, "topics": ["Array", "Two Pointers", "Binary Search"],
         "snippet": "Em um vetor já ordenado, encontre dois números cuja soma seja o alvo usando dois ponteiros."},
        {"id": 1, "title": "Two Sum", "score": 0.89, "topics": ["Array", "Hash Table"],
         "snippet": "Dado um vetor de inteiros e um alvo, devolva os índices de dois números que somam o alvo."},
        {"id": 653, "title": "Two Sum IV - Input is a BST", "score": 0.74, "topics": ["Tree", "Two Pointers"],
         "snippet": "Em uma árvore binária de busca, verifique se existem dois nós cuja soma seja o alvo."},
    ]),
    (("moedas", "troco"), [
        {"id": 322, "title": "Coin Change", "score": 0.95, "topics": ["Dynamic Programming", "Breadth-First Search"],
         "snippet": "Dadas moedas de valores distintos e um total, calcule o menor número de moedas que o formam."},
        {"id": 518, "title": "Coin Change II", "score": 0.81, "topics": ["Dynamic Programming"],
         "snippet": "Conte de quantas formas um total pode ser formado com moedas em quantidade ilimitada."},
    ]),
    (("de tras para frente", "mesmas letras", "palindromo"), [
        {"id": 125, "title": "Valid Palindrome", "score": 0.78, "topics": ["Two Pointers", "String"],
         "snippet": "Verifique se um texto lido de trás para frente, ignorando símbolos, é igual ao original."},
        {"id": 9, "title": "Palindrome Number", "score": 0.69, "topics": ["Math"],
         "snippet": "Diga se um inteiro é igual ao número formado por seus dígitos invertidos."},
    ]),
    (("grafo", "caminho"), [
        {"id": 1091, "title": "Shortest Path in Binary Matrix", "score": 0.84, "topics": ["Breadth-First Search", "Matrix"],
         "snippet": "Encontre o menor caminho do canto superior esquerdo ao inferior direito de uma matriz binária."},
        {"id": 743, "title": "Network Delay Time", "score": 0.80, "topics": ["Graph", "Heap (Priority Queue)"],
         "snippet": "Em um grafo dirigido ponderado, calcule o tempo para todos os nós receberem um sinal."},
    ]),
    (("ordenar",), [
        {"id": 912, "title": "Sort an Array", "score": 0.44, "topics": ["Array", "Sorting"],
         "snippet": "Ordene um vetor de inteiros em ordem crescente sem usar funções prontas."},
        {"id": 75, "title": "Sort Colors", "score": 0.42, "topics": ["Array", "Two Pointers", "Sorting"],
         "snippet": "Ordene um vetor com três valores possíveis em uma única passada."},
    ]),
]
TP2_DEFAULT: list[dict] = []  # Caso 5 (OOD): nada no acervo

THRESHOLD = 0.5  # limiar do supervisionado no formato embedded (above_threshold)


# ---- adaptadores para o formato REAL do TP2 -------------------------------------
def tp1_embedded_payload(query: str, std: dict, top_n: int = 5) -> dict:
    """Resposta no formato de POST /skills/recommend (api/skills.py do TP2), derivada do fixture TP1."""
    ranked = sorted(std["scores"].items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]
    skills = [{"name": n, "score": v, "above_threshold": v >= THRESHOLD} for n, v in ranked]
    return {
        "query": query, "k": 15, "embedding_contract_version": "1.0", "index_split": "train",
        "methods": {
            "supervised_tp1": {"model_kind": "mock", "threshold": THRESHOLD, "skills": skills},
            "retrieval": {"k": 15, "threshold": THRESHOLD, "skills": [], "neighbors": []},
            "hybrid": {"alpha": 0.5, "threshold": THRESHOLD, "skills": skills},
        },
        "params_tuned_on_validation": False,
        "warnings": ["MOCK: resposta simulada; não é o modelo do TP1."],
        "latency_ms": 0.1, "_mock": True,
    }


def tp2_search_payload(query: str, rows: list[dict], k: int) -> dict:
    """Resposta no formato de GET /search (api/main.py do TP2)."""
    return {
        "query": query, "k": k, "embedding_contract_version": "1.0", "index_split": "train",
        "results": [{"exercise_id": r["id"], "title_pt": r["title"], "similarity_score": r["score"],
                     "difficulty": "Medium", "skills": r["topics"], "snippet": r.get("snippet", "")}
                    for r in rows[:k]],
        "search_time_ms": 1, "_mock": True,
    }


def tp1_repo_payload(text: str, std: dict) -> dict:
    """Resposta no formato da API do repositório do TP1 (POST /predict {"enunciado"})."""
    ranked = sorted(std["scores"].items(), key=lambda kv: (-kv[1], kv[0]))
    return {"skills": [{"skill": n, "confidence": v} for n, v in ranked if n in std["skills"]],
            "model_version": "mock", "input_length": len(text), "_mock": True}
