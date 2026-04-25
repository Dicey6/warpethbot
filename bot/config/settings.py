"""
Warp Bot — Centralized Settings
All configuration loaded from environment via pydantic-settings.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Telegram ───────────────────────────────────────────────────────────
    bot_token: str
    bot_username: str = "WarpBot"
    admin_ids: List[int] = []

    @field_validator("admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, v):
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        if isinstance(v, int):
            return [v]
        return v

    # ── Database ───────────────────────────────────────────────────────────
    database_url: str
    db_pool_size: int = 20
    db_max_overflow: int = 10

    @field_validator("database_url", mode="before")
    @classmethod
    def coerce_async_driver(cls, v):
        if isinstance(v, str):
            from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
            if v.startswith("postgresql://"):
                v = "postgresql+asyncpg://" + v[len("postgresql://"):]
            elif v.startswith("postgres://"):
                v = "postgresql+asyncpg://" + v[len("postgres://"):]
            parts = urlsplit(v)
            q = [(k, val) for k, val in parse_qsl(parts.query) if k != "sslmode"]
            v = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(q), parts.fragment))
        return v

    # ── Redis ──────────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    redis_ttl: int = 3600

    # ── Solana ─────────────────────────────────────────────────────────────
    solana_rpc_url: str = "https://api.mainnet-beta.solana.com"
    solana_ws_url: str = "wss://api.mainnet-beta.solana.com"
    helius_api_key: str = ""

    # ── DEX APIs ───────────────────────────────────────────────────────────
    dexscreener_api_url: str = "https://api.dexscreener.com/latest/dex"
    jupiter_api_url: str = "https://quote-api.jup.ag/v6"
    jupiter_price_api_url: str = "https://price.jup.ag/v4"

    # ── Encryption ─────────────────────────────────────────────────────────
    encryption_key: str  # 64-char hex → 32-byte AES-256 key

    # ── Brand ──────────────────────────────────────────────────────────────
    bot_name: str = "Warp Bot"
    bot_version: str = "1.0.0"
    bot_tagline: str = "Trade at the speed of light."
    support_username: str = "@WarpBotSupport"
    website_url: str = "https://warpbot.io"
    twitter_url: str = "https://twitter.com/warpbot"
    docs_url: str = "https://docs.warpbot.io"

    # ── Trading Defaults ───────────────────────────────────────────────────
    default_slippage_bps: int = 500
    default_priority_fee_lamports: int = 100_000
    default_buy_amount_sol: float = 0.5
    trading_fee_bps: int = 100
    referral_fee_bps: int = 20

    # ── Logging ────────────────────────────────────────────────────────────
    log_level: str = "INFO"
    log_file: str = "logs/bot.log"

    # ── Rate Limiting ──────────────────────────────────────────────────────
    rate_limit_messages: int = 30
    rate_limit_period: int = 60

    # ── Derived helpers ────────────────────────────────────────────────────
    @property
    def encryption_key_bytes(self) -> bytes:
        return bytes.fromhex(self.encryption_key)

    @property
    def is_production(self) -> bool:
        return "mainnet" in self.solana_rpc_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
