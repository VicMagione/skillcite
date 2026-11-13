# Especificação de Contratos de Integração — TP3

## 1. Contrato TP1: Classificador de Skills
* **Método:** `POST /predict`
* **Request:**
```json
{
  "text": "Dado um vetor de inteiros nums e um alvo target, retorne os índices..."
}
```
* **Response (200 OK):**
```json
{
  "skills": ["Array", "Hash Table"],
  "scores": {
    "Array": 0.94,
    "Hash Table": 0.88
  }
}
```

---

## 2. Contrato TP2: Retrieval Híbrido
* **Método:** `POST /skills/recommend`
* **Request:**
```json
{
  "query": "Dado um vetor de inteiros nums e um alvo target...",
  "k": 5
}
```
* **Response (200 OK):**
```json
{
  "results": [
    {
      "id": 1,
      "title": "Two Sum",
      "score": 0.89,
      "topics": ["Array", "Hash Table"]
    }
  ]
}
```

---

## 3. Contrato TP3: Assistente RAG
* **Método:** `POST /assistant`
* **Decisões:** `RESPONDER`, `ABSTER`, `PEDIR_ESCLARECIMENTO`.
