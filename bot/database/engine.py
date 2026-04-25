"""
Warp Bot — Database Engine
Async SQLAlchemy engine with connection pooling.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from bot.config import settings
from bot.config.logging_config import get_logger

logger = get_logger(__name__)

def _connect_args() -> dict:
    import os
    from urllib.parse import urlsplit, parse_qs
    raw = os.environ.get("DATABASE_URL", "")
    sslmode = (parse_qs(urlsplit(raw).query).get("sslmode", [""])[0] or "").lower()
    if sslmode in ("require", "verify-ca", "verify-full"):
        return {"ssl": True}
    return {}


engine: AsyncEngine = create_async_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False,
    connect_args=_connect_args(),
)

async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Context manager providing a transactional database session."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Create all tables. Used at startup."""
    from .models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("database_initialized", tables="all")


async def close_db() -> None:
    """Dispose engine connection pool."""
    await engine.dispose()
    logger.info("database_pool_closed")
