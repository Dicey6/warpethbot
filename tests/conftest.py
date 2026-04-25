"""
Warp Bot — Test Configuration
Shared fixtures: in-memory DB, mock Redis, mock Telegram bot.
"""
from __future__ import annotations

import asyncio
import os
from decimal import Decimal
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# Force test environment before any bot imports
os.environ.setdefault("BOT_TOKEN", "1234567890:AAFakeTokenForTestingPurposesOnly")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("ENCRYPTION_KEY", "a" * 64)
os.environ.setdefault("ADMIN_IDS", "999999999")
os.environ.setdefault("BOT_USERNAME", "WarpTestBot")


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def db_engine():
    """In-memory SQLite engine for tests — no PostgreSQL required."""
    from bot.database.models import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Fresh transactional session per test — rolled back after."""
    session_factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest.fixture
def mock_redis():
    """Mock Redis client — no real Redis needed for unit tests."""
    redis = AsyncMock()
    redis.incr = AsyncMock(return_value=1)
    redis.expire = AsyncMock(return_value=True)
    redis.ping = AsyncMock(return_value=True)
    redis.get = AsyncMock(return_value=None)
    redis.set = AsyncMock(return_value=True)
    return redis


@pytest.fixture
def mock_bot():
    """Mock aiogram Bot instance."""
    bot = AsyncMock()
    bot.send_message = AsyncMock()
    bot.send_photo = AsyncMock()
    bot.get_me = AsyncMock(return_value=MagicMock(username="WarpTestBot", id=123))
    return bot


@pytest.fixture
def sample_tg_user():
    """Fake Telegram User object."""
    user = MagicMock()
    user.id = 100000001
    user.username = "warp_trader"
    user.first_name = "Warp"
    user.last_name = "Trader"
    user.language_code = "en"
    user.is_bot = False
    return user


@pytest.fixture
def sample_contract_address():
    return "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # USDC — always has data


@pytest.fixture
def sample_dexscreener_response():
    """Minimal valid Dexscreener API response fixture."""
    return {
        "pairs": [
            {
                "chainId": "solana",
                "dexId": "raydium",
                "url": "https://dexscreener.com/solana/test",
                "pairAddress": "TestPair1111111111111111111111111111111111",
                "baseToken": {"address": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", "name": "USD Coin", "symbol": "USDC"},
                "quoteToken": {"address": "So11111111111111111111111111111111111111112", "name": "Wrapped SOL", "symbol": "SOL"},
                "priceNative": "0.00625",
                "priceUsd": "1.00",
                "txns": {"m5": {"buys": 12, "sells": 8}, "h1": {"buys": 150, "sells": 120}},
                "volume": {"m5": 5000, "h1": 95000, "h6": 400000, "h24": 1200000},
                "priceChange": {"m5": 0.01, "h1": -0.05, "h6": 0.12, "h24": 1.5},
                "liquidity": {"usd": 5000000, "base": 5000000, "quote": 31250},
                "fdv": 45000000000,
                "marketCap": 45000000000,
                "pairCreatedAt": 1680000000000,
                "info": {
                    "websites": [{"url": "https://centre.io"}],
                    "socials": [
                        {"type": "twitter", "url": "https://twitter.com/centre_io"},
                    ],
                },
            }
        ]
    }
