"""Démarrage : sélection des tâches de fond selon `payments_enabled` (main.py)."""
import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

import main
from src.v1.services.derivation import NetworkMismatch


@pytest.fixture
def db(monkeypatch):
    fake = MagicMock()
    fake.connect = AsyncMock()
    monkeypatch.setattr("src.modules.db.db", fake)
    return fake


@pytest.fixture
def deriver(monkeypatch):
    fake = MagicMock()
    fake.check_network = AsyncMock()
    monkeypatch.setattr("src.v1.services.invoices.get_deriver", lambda: fake)
    return fake


@pytest.mark.asyncio
async def test_startup_checks_skipped_when_payments_disabled(monkeypatch, db, deriver):
    monkeypatch.setattr(main.settings, "payments_enabled", False)
    await main.startup_checks()
    db.connect.assert_not_awaited()
    deriver.check_network.assert_not_awaited()


@pytest.mark.asyncio
async def test_startup_checks_connect_db_and_check_network(monkeypatch, db, deriver):
    monkeypatch.setattr(main.settings, "payments_enabled", True)
    await main.startup_checks()
    db.connect.assert_awaited_once()
    deriver.check_network.assert_awaited_once()


@pytest.mark.asyncio
async def test_startup_checks_refuses_wrong_network(monkeypatch, db, deriver):
    monkeypatch.setattr(main.settings, "payments_enabled", True)
    deriver.check_network.side_effect = NetworkMismatch("mauvais réseau")
    with pytest.raises(NetworkMismatch):
        await main.startup_checks()


@pytest.mark.asyncio
async def test_startup_checks_tolerates_unreachable_node(monkeypatch, db, deriver):
    monkeypatch.setattr(main.settings, "payments_enabled", True)
    deriver.check_network.side_effect = OSError("nœud injoignable")
    alerts = MagicMock()
    monkeypatch.setattr("src.utils.alerts.alert", alerts)
    await main.startup_checks()
    assert alerts.call_args.args[0] == "node_unreachable"


def test_no_workers_when_payments_disabled(monkeypatch):
    monkeypatch.setattr(main.settings, "payments_enabled", False)
    assert main.start_workers() == []


@pytest.mark.asyncio
async def test_workers_started_when_payments_enabled(monkeypatch, deriver):
    monkeypatch.setattr(main.settings, "payments_enabled", True)
    for path in ("src.workers.scanner.Scanner", "src.workers.sender.Sender"):
        fake = MagicMock()
        fake.return_value.run = AsyncMock()
        monkeypatch.setattr(path, fake)

    tasks = main.start_workers()
    assert sorted(task.get_name() for task in tasks) == ["scanner", "sender"]
    await asyncio.gather(*tasks)
