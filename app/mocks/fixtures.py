"""Dados determinísticos dos mocks, cobrindo os seis casos obrigatórios.

Seguem exatamente os contratos de contratos_tp1_tp2.md.
Cada regra = (palavras-chave, resposta). A primeira que casar vence.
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
TP2_RULES: list[tuple[tuple[str, ...], list[dict]]] = [
    (("dois numeros", "somam", "soma"), [
        {"id": 167, "title": "Two Sum II - Input Array Is Sorted", "score": 0.93, "topics": ["Array", "Two Pointers", "Binary Search"]},
        {"id": 1, "title": "Two Sum", "score": 0.89, "topics": ["Array", "Hash Table"]},
        {"id": 653, "title": "Two Sum IV - Input is a BST", "score": 0.74, "topics": ["Tree", "Two Pointers"]},
    ]),
    (("moedas", "troco"), [
        {"id": 322, "title": "Coin Change", "score": 0.95, "topics": ["Dynamic Programming", "Breadth-First Search"]},
        {"id": 518, "title": "Coin Change II", "score": 0.81, "topics": ["Dynamic Programming"]},
    ]),
    (("de tras para frente", "mesmas letras", "palindromo"), [
        {"id": 125, "title": "Valid Palindrome", "score": 0.78, "topics": ["Two Pointers", "String"]},
        {"id": 9, "title": "Palindrome Number", "score": 0.69, "topics": ["Math"]},
    ]),
    (("grafo", "caminho"), [
        {"id": 1091, "title": "Shortest Path in Binary Matrix", "score": 0.84, "topics": ["Breadth-First Search", "Matrix"]},
        {"id": 743, "title": "Network Delay Time", "score": 0.80, "topics": ["Graph", "Heap (Priority Queue)"]},
    ]),
    (("ordenar",), [
        {"id": 912, "title": "Sort an Array", "score": 0.44, "topics": ["Array", "Sorting"]},
        {"id": 75, "title": "Sort Colors", "score": 0.42, "topics": ["Array", "Two Pointers", "Sorting"]},
    ]),
]
TP2_DEFAULT: list[dict] = []  # Caso 5 (OOD): nada no acervo
