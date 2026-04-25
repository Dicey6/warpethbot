"""Navigation helpers — replace the previous message instead of stacking new ones."""
from __future__ import annotations

from aiogram.types import CallbackQuery, Message
from aiogram.exceptions import TelegramBadRequest


async def replace(
    callback: CallbackQuery,
    text: str,
    reply_markup=None,
    parse_mode: str = "HTML",
    disable_web_page_preview: bool = True,
) -> Message:
    """
    Replace the message the user just tapped on with a new one.
    Tries edit first (works for text messages); falls back to delete + send
    (needed when the previous message is a photo or otherwise not editable).
    """
    msg = callback.message
    try:
        return await msg.edit_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
            disable_web_page_preview=disable_web_page_preview,
        )
    except TelegramBadRequest:
        try:
            await msg.delete()
        except TelegramBadRequest:
            pass
        return await msg.answer(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
            disable_web_page_preview=disable_web_page_preview,
        )


async def replace_from_message(
    message: Message,
    previous: Message | None,
    text: str,
    reply_markup=None,
    parse_mode: str = "HTML",
    disable_web_page_preview: bool = True,
) -> Message:
    """Delete the user's input + a previous bot message, then send a fresh one."""
    if previous is not None:
        try:
            await previous.delete()
        except TelegramBadRequest:
            pass
    try:
        await message.delete()
    except TelegramBadRequest:
        pass
    return await message.answer(
        text=text,
        reply_markup=reply_markup,
        parse_mode=parse_mode,
        disable_web_page_preview=disable_web_page_preview,
    )
