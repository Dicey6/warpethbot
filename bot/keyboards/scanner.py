"""
Warp Bot — Scanner Keyboards
Buy/Sell/Slippage controls displayed under every token scan result.
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def scanner_result_keyboard(contract_address: str, chart_url: str) -> InlineKeyboardMarkup:
    """
    Full trading action panel rendered beneath a token scan result.
    Buy presets | Sell presets | Slippage | Chart | Back
    """
    builder = InlineKeyboardBuilder()

    # ── BUY ──────────────────────────────────────────────────────────
    builder.row(
        InlineKeyboardButton(text="━━━━  ⚡ BUY  ━━━━", callback_data="noop"),
    )
    builder.row(
        InlineKeyboardButton(text="0.5 SOL", callback_data=f"trade:buy:{contract_address}:0.5"),
        InlineKeyboardButton(text="1 SOL",   callback_data=f"trade:buy:{contract_address}:1.0"),
        InlineKeyboardButton(text="2 SOL",   callback_data=f"trade:buy:{contract_address}:2.0"),
        InlineKeyboardButton(text="✏️ Custom", callback_data=f"trade:buy_custom:{contract_address}"),
    )

    # ── SELL ─────────────────────────────────────────────────────────
    builder.row(
        InlineKeyboardButton(text="━━━━  💸 SELL  ━━━━", callback_data="noop"),
    )
    builder.row(
        InlineKeyboardButton(text="25%",  callback_data=f"trade:sell:{contract_address}:25"),
        InlineKeyboardButton(text="50%",  callback_data=f"trade:sell:{contract_address}:50"),
        InlineKeyboardButton(text="75%",  callback_data=f"trade:sell:{contract_address}:75"),
        InlineKeyboardButton(text="100%", callback_data=f"trade:sell:{contract_address}:100"),
    )

    # ── SLIPPAGE ─────────────────────────────────────────────────────
    builder.row(
        InlineKeyboardButton(text="━━  🎛 SLIPPAGE  ━━", callback_data="noop"),
    )
    builder.row(
        InlineKeyboardButton(text="Auto",   callback_data=f"slippage:auto:{contract_address}"),
        InlineKeyboardButton(text="5%",     callback_data=f"slippage:500:{contract_address}"),
        InlineKeyboardButton(text="10%",    callback_data=f"slippage:1000:{contract_address}"),
        InlineKeyboardButton(text="✏️ Custom", callback_data=f"slippage:custom:{contract_address}"),
    )

    # ── LINKS + NAVIGATION ───────────────────────────────────────────
    builder.row(
        InlineKeyboardButton(text="📊 Chart", url=chart_url),
        InlineKeyboardButton(text="🔍 Dexscreener", url=f"https://dexscreener.com/solana/{contract_address}"),
    )
    builder.row(
        InlineKeyboardButton(text="🔄 Rescan", callback_data=f"scanner:rescan:{contract_address}"),
        InlineKeyboardButton(text="🏠 Home", callback_data="menu:back"),
    )

    return builder.as_markup()


def scanner_slippage_keyboard(contract_address: str) -> InlineKeyboardMarkup:
    """Slippage selection panel (standalone)."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="Auto (Smart)", callback_data=f"slippage:auto:{contract_address}"),
    )
    builder.row(
        InlineKeyboardButton(text="1%",  callback_data=f"slippage:100:{contract_address}"),
        InlineKeyboardButton(text="3%",  callback_data=f"slippage:300:{contract_address}"),
        InlineKeyboardButton(text="5%",  callback_data=f"slippage:500:{contract_address}"),
        InlineKeyboardButton(text="10%", callback_data=f"slippage:1000:{contract_address}"),
    )
    builder.row(
        InlineKeyboardButton(text="✏️ Enter Custom %", callback_data=f"slippage:custom:{contract_address}"),
    )
    builder.row(
        InlineKeyboardButton(text="◀️ Back", callback_data=f"scanner:rescan:{contract_address}"),
    )
    return builder.as_markup()
