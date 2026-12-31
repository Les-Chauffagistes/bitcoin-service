import pytest
from pydantic import ValidationError

from src.settings import PAYMENT_SETTINGS, Settings


def _settings(monkeypatch, **env) -> Settings:
    for name in PAYMENT_SETTINGS:
        monkeypatch.delenv(name.upper(), raising=False)
    monkeypatch.delenv("PAYMENTS_ENABLED", raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return Settings(_env_file=None)  # type: ignore[call-arg]


def test_payments_enabled_requires_payment_settings(monkeypatch):
    with pytest.raises(ValidationError) as exc:
        _settings(monkeypatch)
    for name in PAYMENT_SETTINGS:
        assert name.upper() in str(exc.value)


def test_payments_disabled_needs_only_chain_settings(monkeypatch):
    settings = _settings(monkeypatch, PAYMENTS_ENABLED="false")
    assert settings.payments_enabled is False
    assert settings.xpub is None and settings.database_url is None


def test_payments_enabled_with_all_settings(monkeypatch):
    settings = _settings(
        monkeypatch,
        XPUB="xpub-test",
        SHOP_WEBHOOK_URL="http://shop.invalid/hook",
        SHOP_WEBHOOK_SECRET="s" * 32,
        API_TOKEN="t" * 32,
        DATABASE_URL="postgresql://u:p@h/db",
    )
    assert settings.payments_enabled is True


def test_short_secret_still_rejected_when_provided(monkeypatch):
    with pytest.raises(ValidationError):
        _settings(monkeypatch, PAYMENTS_ENABLED="false", API_TOKEN="court")
