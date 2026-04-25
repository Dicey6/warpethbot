"""
Warp Bot — Global Error Handler
Catches all unhandled exceptions from handlers and callbacks.
Logs them, notifies admins, and sends a clean message to the user.
"""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import ExceptionTypeFilter
from aiogram.types import ErrorEvent, Update

from bot.config import settings
from bot.config.logging_config import get_logger

router = Router(name="errors")
logger = get_logger(__name__)

_USER_ERROR_MSG = (
    "⚠️ <b>Something hit a speed bump.</b>\n\n"
    "Warp Bot encountered an unexpected error.\n"
    "Our team has been notified and is already on it.\n\n"
    f"If this persists, reach out to {settings.support_username}"
)


@router.errors()
async def global_error_handler(event: ErrorEvent) -> None:
    exc = event.exception
    update: Update | None = event.update

    # Extract context for logging
    user_id = None
    chat_id = None
    if update:
        if update.message:
            user_id = update.message.from_user.id if update.message.from_user else None
            chat_id = update.message.chat.id
        elif update.callback_query:
            user_id = update.callback_query.from_user.id
            chat_id = update.callback_query.message.chat.id if update.callback_query.message else None

    logger.error(
        "unhandled_exception",
        exc_type=type(exc).__name__,
        exc_msg=str(exc),
        user_id=user_id,
        update_id=update.update_id if update else None,
    )

    # Notify admins
    if update:
        try:
            from aiogram import Bot
            bot: Bot = update.bot
            for admin_id in settings.admin_ids:
                await bot.send_message(
                    admin_id,
                    f"🚨 <b>Warp Bot Error</b>\n\n"
                    f"<b>Type:</b> <code>{type(exc).__name__}</code>\n"
                    f"<b>Msg:</b> <code>{str(exc)[:300]}</code>\n"
                    f"<b>User:</b> <code>{user_id}</code>",
                )
        except Exception:
            pass

    # Respond to user
    try:
        if update and update.message:
            await update.message.answer(_USER_ERROR_MSG, parse_mode="HTML")
        elif update and update.callback_query:
            await update.callback_query.answer(
                "⚠️ Something went wrong. Please try again.", show_alert=True
            )
    except Exception:
        pass
