# Parte A — Integrador de Contratos

## Estrutura
- `app/config.py` — Settings lidas do `.env` (URLs, timeout, retries, limiares, mocks, falha simulada)
- `app/clients/tp1.py`, `tp2.py` — clientes HTTP com validação de contrato e erros tipados
- `app/clients/factory.py` — `build_clients(settings)` escolhe real ou mock
- `app/mocks/` — mocks em processo (`httpx.MockTransport`) e servidor opcional (`python -m app.mocks.server`)
- `tests/` — contrato, clientes, falhas, seis casos, config e testes `live`

## Uso (para as Pessoas B, C e D)
```python
from app.config import get_settings
from app.clients import build_clients
from app.errors import ServiceError

settings = get_settings()
tp1, tp2 = build_clients(settings)
try:
    cls = tp1.predict(query)          # Classification: skills, scores, top_score, margin
    ev  = tp2.recommend(query, k=5)   # RetrievalResult: results[Evidence(id,title,score,topics)]
except ServiceError as e:             # e.service, e.kind, e.user_message()
    ...  # degradar / ABSTER (caso 6)
```

## Rodar
```bash
cp .env.example .env
USE_MOCK_SERVICES=true pytest tests/      # sem rede
pytest -m live                            # contra TP1/TP2 reais
python -m app "sua consulta"              # smoke test manual
```
