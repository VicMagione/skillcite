"""Fábrica: escolhe serviços reais ou mocks conforme USE_MOCK_SERVICES."""
from __future__ import annotations

from app.clients.tp1 import TP1Client
from app.clients.tp2 import TP2Client
from app.config import Settings


def build_clients(settings: Settings) -> tuple[TP1Client, TP2Client]:
    if settings.use_mock_services:
        from app.mocks.transports import mock_tp1_transport, mock_tp2_transport
        t1 = mock_tp1_transport(settings.simulate_fault)
        t2 = mock_tp2_transport(settings.simulate_fault)
    else:
        t1 = t2 = None
    return (TP1Client(settings.tp1_url, settings.tp1_path, settings, transport=t1),
            TP2Client(settings.tp2_url, settings.tp2_path, settings, transport=t2))
