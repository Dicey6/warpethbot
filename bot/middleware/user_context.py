"""
Warp Bot — User Context Middleware
Automatically upserts the Telegram user into the database on every update.
Injects the User ORM object into handler data for convenience.
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

from bot.config.logging_config import get_logger
from bot.services.user_service import UserService

logger = get_logger(__name__)


class UserContextMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        # Extract the Telegram user from any update type
        tg_user = None
        if isinstance(event, Update):
            if event.message:
                tg_user = event.message.from_user
            elif event.callback_query:
                tg_user = event.callback_query.from_user
            elif event.inline_query:
                tg_user = event.inline_query.from_user

        if tg_user and not tg_user.is_bot:
            try:
                user, is_new = await UserService.get_or_create_user(tg_user)
                data["db_user"] = user
                data["is_new_user"] = is_new
            except Exception as exc:
                logger.error("user_context_error", error=str(exc), user_id=tg_user.id)
                data["db_user"] = None
                data["is_new_user"] = False

        return await handler(event, data)
