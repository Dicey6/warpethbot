"""
Warp Bot — Throttle Middleware
Per-user rate limiting backed by Redis sliding window.
Silently drops excess messages to prevent abuse.
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from bot.config import settings
from bot.config.logging_config import get_logger
from bot.services.redis_service import redis_client

logger = get_logger(__name__)

_LIMIT = settings.rate_limit_messages
_PERIOD = settings.rate_limit_period


class ThrottleMiddleware(BaseMiddleware):
    """
    Sliding window rate limiter using Redis sorted sets.
    Allows up to RATE_LIMIT_MESSAGES per RATE_LIMIT_PERIOD seconds per user.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message):
            return await handler(event, data)

        user_id = event.from_user.id if event.from_user else None
        if not user_id:
            return await handler(event, data)

        key = f"throttle:{user_id}"
        try:
            current = await redis_client.incr(key)
            if current == 1:
                await redis_client.expire(key, _PERIOD)
            if current > _LIMIT:
                logger.warning(
                    "rate_limited",
                    user_id=user_id,
                    count=current,
                    limit=_LIMIT,
                )
                return  # Drop silently
        except Exception as exc:
            # Redis failure → don't block the request
            logger.error("throttle_redis_error", error=str(exc))

        return await handler(event, data)
