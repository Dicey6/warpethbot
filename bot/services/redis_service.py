"""
Warp Bot — Redis Service
Async Redis client singleton for rate limiting, caching, and state storage.
"""
from __future__ import annotations

import redis.asyncio as aioredis

from bot.config import settings
from bot.config.logging_config import get_logger

logger = get_logger(__name__)

redis_client: aioredis.Redis = aioredis.from_url(
    settings.redis_url,
    encoding="utf-8",
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    retry_on_timeout=True,
)


async def close_redis() -> None:
    await redis_client.aclose()
    logger.info("redis_connection_closed")


async def ping_redis() -> bool:
    try:
        return await redis_client.ping()
    except Exception as exc:
        logger.error("redis_ping_failed", error=str(exc))
        return False
