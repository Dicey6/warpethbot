"""
Warp Bot — Onboarding Keyboards
Welcome screen, wallet reveal, and post-setup flow.
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def continue_keyboard() -> InlineKeyboardMarkup:
    """Welcome screen — single Continue button."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="⚡ Continue — Engage Warp Drive", callback_data="onboard:continue")
    )
    return builder.as_markup()


def wallet_saved_keyboard() -> InlineKeyboardMarkup:
    """Post wallet-reveal — three actions."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ I Have Saved It", callback_data="onboard:key_saved"),
    )
    builder.row(
        InlineKeyboardButton(text="💳 Fund Wallet", callback_data="onboard:fund"),
        InlineKeyboardButton(text="🚀 🏠 Open Home", callback_data="onboard:main_menu"),
    )
    return builder.as_markup()


def fund_wallet_keyboard(wallet_address: str) -> InlineKeyboardMarkup:
    """Fund wallet prompt with back option."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🚀 🏠 Open Home", callback_data="onboard:main_menu"),
    )
    builder.row(
        InlineKeyboardButton(text="🔄 Check Balance", callback_data="onboard:check_balance"),
    )
    return builder.as_markup()
