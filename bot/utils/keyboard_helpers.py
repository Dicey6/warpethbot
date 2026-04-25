"""
Warp Bot — Keyboard / Message Helpers
Utility wrappers around common Telegram message operations.
Handles the "message not modified" and "message too old to edit" edge cases
that cause noise in logs if left unhandled.
"""
from __future__ import annotations

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InlineKeyboardMarkup, Message, CallbackQuery

from bot.config.logging_config import get_logger

logger = get_logger(__name__)


async def safe_edit(
    callback: CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    parse_mode: str = "HTML",
    disable_web_page_preview: bool = True,
) -> None:
    """
    Edit the callback message. Falls back to sending a new message if
    the original is too old or already identical (Telegram returns 400).
    """
    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
            disable_web_page_preview=disable_web_page_preview,
        )
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc).lower():
            return  # Silently ignore — content hasn't changed
        # Any other 400 — send fresh message
        try:
            await callback.message.answer(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode,
                disable_web_page_preview=disable_web_page_preview,
            )
        except Exception as inner:
            logger.error("safe_edit_fallback_failed", error=str(inner))


async def safe_answer(
    message: Message,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    parse_mode: str = "HTML",
    disable_web_page_preview: bool = True,
) -> Message | None:
    """
    Send a message with graceful error handling.
    Returns the sent message or None on failure.
    """
    try:
        return await message.answer(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
            disable_web_page_preview=disable_web_page_preview,
        )
    except Exception as exc:
        logger.error("safe_answer_failed", error=str(exc), chat_id=message.chat.id)
        return None
