# Parte A — Integrador de Contratos

## Estrutura
- `app/config.py` — Settings lidas do `.env` (URLs, modos, timeout, retries, limiares, mocks, falha simulada); valores inválidos falham na carga
- `app/clients/tp1.py`, `tp2.py` — clientes HTTP com validação de contrato e erros tipados (modos `standalone|repo|embedded` e `generic|search`)
- `app/clients/factory.py` — `build_clients(settings)` escolhe real ou mock
- `app/errors.py` — `ServiceTimeout`, `ServiceUnavailable` (conexão/5xx), `ServiceRejected` (4xx), `ContractViolation`
- `app/logging_utils.py` — `log_event` (JSON) e `request_context()` (`request_id` nos logs e no header `X-Request-ID`)
- `app/mocks/` — mocks em processo (`httpx.MockTransport`) nos formatos esqueleto e **real**, e servidor opcional (`python -m app.mocks.server`, só formato esqueleto)
- `contracts/contratos_tp1_tp2.md` — tabela de contratos, erros, mocks, observabilidade e situações de integração
- `tests/` — contrato (parsers), clientes, falhas, seis casos (3 combinações de modo), config, fixtures reais e testes `live`

## Uso (para as Pessoas B, C e D)
```python
from app.config import get_settings
from app.clients import build_clients
from app.errors import ServiceError
from app.logging_utils import request_context

settings = get_settings()
tp1, tp2 = build_clients(settings)
with request_context() as request_id:      # mesmo request_id em todos os logs desta requisição
    try:
        cls = tp1.predict(query)           # Classification: skills, scores, top_score, margin, service_version
        ev  = tp2.recommend(query, k=5)    # RetrievalResult: results[Evidence(id,title,score,topics,snippet,rank)], service_version
        refs = ev.as_reference()           # [{"id": "E1", "source_id": "...", "title", "snippet", "rank", ...}]
    except ServiceError as e:              # e.service, e.kind, e.status_code, e.user_message() (já logado pelo cliente)
        ...  # degradar / ABSTER (caso 6)
```
`ValueError` indica entrada inválida (consulta vazia, `k` fora de 1..20) e é levantado antes de qualquer chamada HTTP.

## Rodar
```bash
cp .env.example .env
USE_MOCK_SERVICES=true pytest tests/      # sem rede (os testes já usam mocks)
pytest -m live                            # contra TP1/TP2 reais (ajuste TP1_MODE/TP2_MODE/URLs no .env)
python -m app "sua consulta"              # CLI do produto (Parte C): exit 0 RESPONDER, 1 ABSTER/esclarecimento/falha, 2 entrada/config inválida
```
