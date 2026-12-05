import pytest

from app.clients import TP1Client, TP2Client
from app.config import Settings
from app.mocks.transports import mock_tp1_transport, mock_tp2_transport


@pytest.fixture
def settings():
    # sem backoff para os testes ficarem rápidos
    return Settings(use_mock_services=True, max_retries=1, retry_backoff_seconds=0.0)


@pytest.fixture
def tp1(settings):
    with TP1Client(settings.tp1_url, settings.tp1_path, settings, transport=mock_tp1_transport()) as c:
        yield c


@pytest.fixture
def tp2(settings):
    with TP2Client(settings.tp2_url, settings.tp2_path, settings, transport=mock_tp2_transport()) as c:
        yield c


def make_clients(settings, fault=None):
    return (TP1Client(settings.tp1_url, settings.tp1_path, settings, transport=mock_tp1_transport(fault)),
            TP2Client(settings.tp2_url, settings.tp2_path, settings, transport=mock_tp2_transport(fault)))
