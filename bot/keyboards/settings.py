"""
Warp Bot — Settings Keyboards
Full elite settings panel hierarchy.
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def settings_main_keyboard() -> InlineKeyboardMarkup:
    """Top-level settings navigation."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📊 Trading Settings",   callback_data="settings:trading"),
        InlineKeyboardButton(text="⚡ Sniper Settings",    callback_data="settings:sniper"),
    )
    builder.row(
        InlineKeyboardButton(text="🐋 Copy Trade Config",  callback_data="settings:copytrade"),
        InlineKeyboardButton(text="🔔 Notifications",      callback_data="settings:notifications"),
    )
    builder.row(
        InlineKeyboardButton(text="🔐 Security",           callback_data="settings:security"),
    )
    builder.row(
        InlineKeyboardButton(text="◀️ 🏠 Home",   callback_data="menu:back"),
    )
    return builder.as_markup()


def trading_settings_keyboard(
    buy_amount: str,
    slippage_bps: int,
    mev_protection: bool,
) -> InlineKeyboardMarkup:
    mev_label = "🟢 MEV Protection: ON" if mev_protection else "🔴 MEV Protection: OFF"
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text=f"💰 Buy Amount: {buy_amount} SOL",
            callback_data="tsetting:buy_amount"
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text=f"🎛 Slippage: {slippage_bps / 100:.1f}%",
            callback_data="tsetting:slippage"
        ),
    )
    builder.row(
        InlineKeyboardButton(text="⛽ Gas: Standard",  callback_data="tsetting:gas:standard"),
        InlineKeyboardButton(text="⛽ Gas: Fast",       callback_data="tsetting:gas:fast"),
        InlineKeyboardButton(text="⛽ Gas: Turbo",      callback_data="tsetting:gas:turbo"),
    )
    builder.row(
        InlineKeyboardButton(text=mev_label, callback_data="tsetting:mev_toggle"),
    )
    builder.row(
        InlineKeyboardButton(text="◀️ Settings", callback_data="menu:settings"),
    )
    return builder.as_markup()


def sniper_settings_keyboard(
    amount: str,
    min_liq: str,
    anti_rug: bool,
    dev_filter: bool,
) -> InlineKeyboardMarkup:
    anti_rug_label = "🟢 Anti-Rug: ON" if anti_rug else "🔴 Anti-Rug: OFF"
    dev_filter_label = "🟢 Dev Filter: ON" if dev_filter else "🔴 Dev Filter: OFF"
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=f"⚡ Snipe Amount: {amount} SOL", callback_data="snipe:amount"),
    )
    builder.row(
        InlineKeyboardButton(text=f"💧 Min Liquidity: {min_liq} SOL", callback_data="snipe:min_liq"),
    )
    builder.row(
        InlineKeyboardButton(text=anti_rug_label,    callback_data="snipe:anti_rug_toggle"),
        InlineKeyboardButton(text=dev_filter_label,  callback_data="snipe:dev_filter_toggle"),
    )
    builder.row(
        InlineKeyboardButton(text="📋 Watched Wallets", callback_data="snipe:watched_wallets"),
    )
    builder.row(
        InlineKeyboardButton(text="◀️ Settings", callback_data="menu:settings"),
    )
    return builder.as_markup()


def copytrade_settings_keyboard(
    copy_size: str,
    max_pos: str,
    auto_sell: bool,
) -> InlineKeyboardMarkup:
    auto_sell_label = "🟢 Auto-Sell: ON" if auto_sell else "🔴 Auto-Sell: OFF"
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=f"📋 Target Wallets", callback_data="ct:wallets"),
    )
    builder.row(
        InlineKeyboardButton(text=f"💰 Copy Size: {copy_size} SOL",  callback_data="ct:copy_size"),
        InlineKeyboardButton(text=f"🔒 Max Position: {max_pos} SOL", callback_data="ct:max_pos"),
    )
    builder.row(
        InlineKeyboardButton(text=auto_sell_label, callback_data="ct:auto_sell_toggle"),
    )
    builder.row(
        InlineKeyboardButton(text="🚫 Blacklist",   callback_data="ct:blacklist"),
        InlineKeyboardButton(text="📐 Sell Rules",  callback_data="ct:sell_rules"),
    )
    builder.row(
        InlineKeyboardButton(text="◀️ Settings", callback_data="menu:settings"),
    )
    return builder.as_markup()


def notifications_keyboard(
    whale: bool,
    dev_sell: bool,
    migration: bool,
    sniper: bool,
    execution: bool,
) -> InlineKeyboardMarkup:
    def _toggle(flag: bool, label: str) -> str:
        return f"{'🟢' if flag else '🔴'} {label}"

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=_toggle(whale, "Whale Alerts"),     callback_data="notif:whale"),
        InlineKeyboardButton(text=_toggle(dev_sell, "Dev Sell Alerts"), callback_data="notif:dev_sell"),
    )
    builder.row(
        InlineKeyboardButton(text=_toggle(migration, "Migration Alerts"), callback_data="notif:migration"),
        InlineKeyboardButton(text=_toggle(sniper, "Sniper Alerts"),       callback_data="notif:sniper"),
    )
    builder.row(
        InlineKeyboardButton(text=_toggle(execution, "Execution Alerts"), callback_data="notif:execution"),
    )
    builder.row(
        InlineKeyboardButton(text="◀️ Settings", callback_data="menu:settings"),
    )
    return builder.as_markup()


def security_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔑 Export Private Key",    callback_data="security:export_key"),
    )
    builder.row(
        InlineKeyboardButton(text="🛡 Anti-Phishing Code",    callback_data="security:antiphishing"),
        InlineKeyboardButton(text="🔒 Session Lock",          callback_data="security:session_lock"),
    )
    builder.row(
        InlineKeyboardButton(text="⚠️ Security Notice",       callback_data="security:notice"),
    )
    builder.row(
        InlineKeyboardButton(text="♻️ Reset Wallet",          callback_data="security:reset_wallet"),
    )
    builder.row(
        InlineKeyboardButton(text="◀️ Settings", callback_data="menu:settings"),
    )
    return builder.as_markup()


def reset_wallet_confirm_keyboard() -> InlineKeyboardMarkup:
    """Two-step inline confirm before tearing down a wallet."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="❌ Cancel — Keep Wallet", callback_data="security:reset_cancel"),
    )
    builder.row(
        InlineKeyboardButton(text="⚠️ I Understand — Continue", callback_data="security:reset_step2"),
    )
    return builder.as_markup()
