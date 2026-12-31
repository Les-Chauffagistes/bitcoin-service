from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    server_port: int
    bitcoin_rpc_host: str
    bitcoin_rpc_port: int = 8332
    bitcoin_rpc_user: str
    bitcoin_rpc_password: str
    bitcoin_rpc_wallet: str = "bitcoin-service"
    bitcoin_network: Literal["main", "testnet4", "regtest"]

    # Paiements (factures, scanner, webhook) : désactivables pour un déploiement qui ne sert que les
    # données de chaîne. Activés, tous les réglages « paiements » ci-dessous sont obligatoires.
    payments_enabled: bool = True

    xpub: str | None = None
    fee_min_sats: int = 500
    fee_max_sats: int = 20_000
    price_max_age_seconds: int = 1800

    min_confirmations: int = Field(default=3, ge=1)
    scan_interval_seconds: int = Field(default=15, ge=1)
    dust_sats: int = 1_000

    shop_webhook_url: str | None = None
    shop_webhook_secret: str | None = Field(default=None, min_length=32)
    webhook_timeout_seconds: float = 10
    sender_interval_seconds: float = 2

    api_token: str | None = Field(default=None, min_length=32)
    database_url: str | None = None

    model_config = {"env_file": ".env"}

    @model_validator(mode="after")
    def _require_payment_settings(self):
        if self.payments_enabled:
            missing = [name for name in PAYMENT_SETTINGS if getattr(self, name) is None]
            if missing:
                raise ValueError(
                    "PAYMENTS_ENABLED est actif, réglages manquants : "
                    + ", ".join(name.upper() for name in missing)
                    + " (ou PAYMENTS_ENABLED=false pour ne servir que les données de chaîne)"
                )
        return self


PAYMENT_SETTINGS = ("xpub", "shop_webhook_url", "shop_webhook_secret", "api_token", "database_url")


settings = Settings()  # type: ignore[call-arg]
