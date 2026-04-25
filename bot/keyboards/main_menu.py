"""
Warp Bot — Main Menu Keyboard
Premium trading terminal dashboard layout.
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    # Row 1: Primary trading actions
    builder.row(
        InlineKeyboardButton(text="💰 Buy & Sell", callback_data="menu:buysell"),
        InlineKeyboardButton(text="📡 Token Scanner", callback_data="menu:scanner"),
    )
    # Row 2: Sniper suite
    builder.row(
        InlineKeyboardButton(text="⚡ Sniper", callback_data="menu:sniper"),
        InlineKeyboardButton(text="🎯 Dev Sniping", callback_data="menu:devsnipe"),
    )
    # Row 3: Copy + Positions
    builder.row(
        InlineKeyboardButton(text="🐋 Copy Trade", callback_data="menu:copytrade"),
        InlineKeyboardButton(text="📈 Positions", callback_data="menu:positions"),
    )
    # Row 4: Portfolio + Orders
    builder.row(
        InlineKeyboardButton(text="📊 Portfolio", callback_data="menu:portfolio"),
        InlineKeyboardButton(text="📉 Limit Orders", callback_data="menu:limitorders"),
    )
    # Row 5: DCA + Withdraw
    builder.row(
        InlineKeyboardButton(text="🔁 DCA Orders", callback_data="menu:dca"),
        InlineKeyboardButton(text="💸 Withdraw", callback_data="menu:withdraw"),
    )
    # Row 6: Rewards + Referral
    builder.row(
        InlineKeyboardButton(text="🎁 Rewards", callback_data="menu:rewards"),
        InlineKeyboardButton(text="👥 Referral", callback_data="menu:referral"),
    )
    # Row 7: Settings + Refresh
    builder.row(
        InlineKeyboardButton(text="⚙️ Settings", callback_data="menu:settings"),
        InlineKeyboardButton(text="🔄 Refresh", callback_data="menu:refresh"),
    )
    # Row 8: Support (full width)
    builder.row(
        InlineKeyboardButton(text="🛟 Support", callback_data="menu:support"),
    )

    return builder.as_markup()
