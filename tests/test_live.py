"""Contrato contra os serviços REAIS. Rode: pytest -m live

Configure o .env para o seu ambiente (ver .env.example, bloco "serviços reais"):
  TP1_MODE=embedded TP2_MODE=search TP1_SERVICE_URL=http://localhost:8000 TP2_SERVICE_URL=http://localhost:8000
Só pulamos quando o serviço está fora do ar (timeout/conexão). Contrato violado ou requisição
recusada (4xx) é falha do teste: pular nesses casos esconderia exatamente o que ele deve detectar.
"""
import pytest

from app.clients import build_clients
from app.config import get_settings
from app.errors import ServiceError

pytestmark = pytest.mark.live
DOWN = {"timeout", "connection"}


@pytest.fixture(scope="module")
def clients():
    s = get_settings()
    if s.use_mock_services:
        pytest.skip("USE_MOCK_SERVICES=true")
    return build_clients(s)


def _call_or_skip(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except ServiceError as e:
        if e.kind in DOWN:
            pytest.skip(f"{e.service} fora do ar: {e}")
        raise


def test_live_tp1(clients):
    c = _call_or_skip(clients[0].predict, "Dado um vetor de inteiros nums e um alvo target, retorne os índices.")
    assert isinstance(c.skills, list) and all(0.0 <= v <= 1.0 for v in c.scores.values())


def test_live_tp2(clients):
    r = _call_or_skip(clients[1].recommend, "Dado um vetor de inteiros nums e um alvo target", k=3)
    assert len(r.results) <= 3
    assert [e.rank for e in r.results] == list(range(1, len(r.results) + 1))
    if clients[1].settings.tp2_mode == "search":
        assert all(e.snippet for e in r.results), "o /search real deve devolver snippet"
