"""Contrato contra os serviços REAIS (TP1 :8001 e TP2 :8002). Rode: pytest -m live"""
import pytest

from app.clients import build_clients
from app.config import get_settings
from app.errors import ServiceError

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def clients():
    s = get_settings()
    if s.use_mock_services:
        pytest.skip("USE_MOCK_SERVICES=true")
    return build_clients(s)


def test_live_tp1(clients):
    try:
        c = clients[0].predict("Dado um vetor de inteiros nums e um alvo target, retorne os índices.")
    except ServiceError as e:
        pytest.skip(f"TP1 fora do ar: {e}")
    assert isinstance(c.skills, list)


def test_live_tp2(clients):
    try:
        r = clients[1].recommend("Dado um vetor de inteiros nums e um alvo target", k=3)
    except ServiceError as e:
        pytest.skip(f"TP2 fora do ar: {e}")
    assert len(r.results) <= 3
