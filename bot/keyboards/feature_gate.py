"""
Warp Bot — Feature Gate Keyboard
Reusable keyboard shown for all V1 features that require a funded wallet.
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def feature_gate_keyboard(back_callback: str = "menu:back") -> InlineKeyboardMarkup:
    """Standard gate keyboard — Fund / Refresh / Back."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="💳 Fund Wallet", callback_data="action:fund_wallet"),
        InlineKeyboardButton(text="🔄 Refresh", callback_data="action:refresh_balance"),
    )
    builder.row(
        InlineKeyboardButton(text="◀️ 🏠 Home", callback_data=back_callback),
    )
    return builder.as_markup()


def back_only_keyboard(back_callback: str = "menu:back") -> InlineKeyboardMarkup:
    """Minimal back navigation."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="◀️ 🏠 Home", callback_data=back_callback),
    )
    return builder.as_markup()
