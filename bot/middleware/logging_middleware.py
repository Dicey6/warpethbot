"""
Warp Bot — Logging Middleware
Structured logging for all incoming updates. Measures handler latency.
"""
from __future__ import annotations

import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

from bot.config.logging_config import get_logger

logger = get_logger(__name__)


class LoggingMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        start = time.perf_counter()

        user_id = None
        event_type = type(event).__name__
        text_preview = None

        if isinstance(event, Update):
            if event.message:
                user_id = event.message.from_user.id if event.message.from_user else None
                text_preview = (event.message.text or "")[:50]
                event_type = "message"
            elif event.callback_query:
                user_id = event.callback_query.from_user.id
                text_preview = event.callback_query.data
                event_type = "callback"

        try:
            result = await handler(event, data)
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info(
                "update_processed",
                event_type=event_type,
                user_id=user_id,
                preview=text_preview,
                elapsed_ms=f"{elapsed_ms:.1f}",
            )
            return result
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.error(
                "update_failed",
                event_type=event_type,
                user_id=user_id,
                preview=text_preview,
                elapsed_ms=f"{elapsed_ms:.1f}",
                error=str(exc),
            )
            raise
