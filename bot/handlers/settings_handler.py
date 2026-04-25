"""
Warp Bot — Advanced Settings Handler
Full elite settings system: Trading, Sniper, Copy Trade, Notifications, Security.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter
from aiogram.types import CallbackQuery, Message

from bot.config.logging_config import get_logger
from bot.database.engine import get_db_session
from bot.database.repository import SettingsRepository, WalletRepository
from bot.keyboards.settings import (
    settings_main_keyboard,
    trading_settings_keyboard,
    sniper_settings_keyboard,
    copytrade_settings_keyboard,
    notifications_keyboard,
    security_keyboard,
    reset_wallet_confirm_keyboard,
)
from bot.keyboards.feature_gate import back_only_keyboard
from bot.services.user_service import UserService
from bot.wallet.generator import WalletGenerator

router = Router(name="settings")
logger = get_logger(__name__)


class SettingsState(StatesGroup):
    awaiting_buy_amount = State()
    awaiting_slippage = State()
    awaiting_sniper_amount = State()
    awaiting_min_liquidity = State()
    awaiting_copy_size = State()
    awaiting_max_position = State()
    awaiting_key_export_confirm = State()
    awaiting_reset_wallet_confirm = State()


SETTINGS_HEADER = """
⚙️ <b>WARP SETTINGS — ELITE CONFIGURATION</b>
<i>Precision-tuned for maximum velocity.</i>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Configure every aspect of your trading terminal. Every parameter optimized means every millisecond counts.

Select a settings module:
"""


@router.callback_query(F.data == "menu:settings")
async def cb_settings_main(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        text=SETTINGS_HEADER,
        parse_mode="HTML",
        reply_markup=settings_main_keyboard(),
    )


# ── TRADING SETTINGS ─────────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:trading")
async def cb_trading_settings(callback: CallbackQuery) -> None:
    await callback.answer()
    user_id = callback.from_user.id

    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_trading(user_id)
        buy_amount = str(s.buy_amount_sol)
        slippage_bps = s.slippage_bps
        mev = s.mev_protection

    text = (
        "📊 <b>TRADING SETTINGS</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"<b>Buy Amount:</b>    <code>{buy_amount} SOL</code>\n"
        f"<b>Slippage:</b>      <code>{slippage_bps / 100:.1f}%</code>\n"
        f"<b>MEV Protection:</b> {'🟢 Enabled' if mev else '🔴 Disabled'}\n\n"
        "<i>Tap any button to modify a setting.</i>"
    )

    await callback.message.answer(
        text=text,
        parse_mode="HTML",
        reply_markup=trading_settings_keyboard(buy_amount, slippage_bps, mev),
    )


@router.callback_query(F.data == "tsetting:buy_amount")
async def cb_set_buy_amount(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(SettingsState.awaiting_buy_amount)
    await callback.message.answer(
        "💰 <b>Set Default Buy Amount</b>\n\nEnter the default SOL amount for quick buys:\n\n<i>Example:</i> <code>0.5</code>",
        parse_mode="HTML",
    )


@router.message(StateFilter(SettingsState.awaiting_buy_amount))
async def handle_buy_amount_input(message: Message, state: FSMContext) -> None:
    from bot.utils.validators import parse_sol_amount
    amount = parse_sol_amount(message.text or "")
    if not amount:
        await message.answer("⚠️ Invalid. Enter a positive number like <code>0.5</code>", parse_mode="HTML")
        return

    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_trading(message.from_user.id)
        s.buy_amount_sol = amount

    await state.clear()
    await message.answer(
        f"✅ <b>Default buy amount set to</b> <code>{amount} SOL</code>\n\n⚡ Warp Bot will use this for all quick buy actions.",
        parse_mode="HTML",
        reply_markup=settings_main_keyboard(),
    )


@router.callback_query(F.data == "tsetting:slippage")
async def cb_set_slippage(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(SettingsState.awaiting_slippage)
    await callback.message.answer(
        "🎛 <b>Set Default Slippage</b>\n\nEnter slippage percentage (0.1–50):\n\n<i>Example:</i> <code>5</code>",
        parse_mode="HTML",
    )


@router.message(StateFilter(SettingsState.awaiting_slippage))
async def handle_slippage_input(message: Message, state: FSMContext) -> None:
    from bot.utils.validators import parse_slippage
    bps = parse_slippage(message.text or "")
    if not bps:
        await message.answer("⚠️ Invalid. Enter a value between <code>0.1</code> and <code>50</code>", parse_mode="HTML")
        return

    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_trading(message.from_user.id)
        s.slippage_bps = bps

    await state.clear()
    await message.answer(
        f"✅ <b>Slippage set to</b> <code>{bps / 100:.1f}%</code>",
        parse_mode="HTML",
        reply_markup=settings_main_keyboard(),
    )


@router.callback_query(F.data.startswith("tsetting:gas:"))
async def cb_set_gas(callback: CallbackQuery) -> None:
    preset = callback.data.split(":")[2]
    gas_map = {"standard": 100_000, "fast": 200_000, "turbo": 500_000}
    lamports = gas_map.get(preset, 100_000)

    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_trading(callback.from_user.id)
        s.priority_fee_lamports = lamports

    label = preset.capitalize()
    await callback.answer(f"⛽ Gas preset: {label}", show_alert=False)


@router.callback_query(F.data == "tsetting:mev_toggle")
async def cb_mev_toggle(callback: CallbackQuery) -> None:
    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_trading(callback.from_user.id)
        s.mev_protection = not s.mev_protection
        new_state = s.mev_protection

    label = "🟢 Enabled" if new_state else "🔴 Disabled"
    await callback.answer(f"MEV Protection: {label}", show_alert=False)


# ── SNIPER SETTINGS ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:sniper")
async def cb_sniper_settings(callback: CallbackQuery) -> None:
    await callback.answer()
    user_id = callback.from_user.id

    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_sniper(user_id)

    text = (
        "⚡ <b>SNIPER SETTINGS</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"<b>Snipe Amount:</b>     <code>{s.sniper_amount_sol} SOL</code>\n"
        f"<b>Min Liquidity:</b>   <code>{s.min_liquidity_sol} SOL</code>\n"
        f"<b>Max Buy Tax:</b>     <code>{s.max_buy_tax_pct}%</code>\n"
        f"<b>Anti-Rug:</b>        {'🟢 ON' if s.anti_rug_enabled else '🔴 OFF'}\n"
        f"<b>Dev Filter:</b>      {'🟢 ON' if s.dev_wallet_filter else '🔴 OFF'}\n\n"
        "<i>Configure sniper parameters for maximum precision.</i>"
    )

    await callback.message.answer(
        text=text,
        parse_mode="HTML",
        reply_markup=sniper_settings_keyboard(
            str(s.sniper_amount_sol),
            str(s.min_liquidity_sol),
            s.anti_rug_enabled,
            s.dev_wallet_filter,
        ),
    )


@router.callback_query(F.data == "snipe:anti_rug_toggle")
async def cb_anti_rug_toggle(callback: CallbackQuery) -> None:
    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_sniper(callback.from_user.id)
        s.anti_rug_enabled = not s.anti_rug_enabled
        label = "🟢 ON" if s.anti_rug_enabled else "🔴 OFF"
    await callback.answer(f"Anti-Rug Filter: {label}", show_alert=False)


@router.callback_query(F.data == "snipe:dev_filter_toggle")
async def cb_dev_filter_toggle(callback: CallbackQuery) -> None:
    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_sniper(callback.from_user.id)
        s.dev_wallet_filter = not s.dev_wallet_filter
        label = "🟢 ON" if s.dev_wallet_filter else "🔴 OFF"
    await callback.answer(f"Dev Wallet Filter: {label}", show_alert=False)


# ── COPY TRADE SETTINGS ───────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:copytrade")
async def cb_copytrade_settings(callback: CallbackQuery) -> None:
    await callback.answer()
    user_id = callback.from_user.id

    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_copytrade(user_id)

    text = (
        "🐋 <b>COPY TRADE SETTINGS</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"<b>Target Wallets:</b>   <code>{len(s.target_wallets or [])} configured</code>\n"
        f"<b>Copy Size:</b>        <code>{s.copy_size_sol} SOL</code>\n"
        f"<b>Max Position:</b>     <code>{s.max_position_sol} SOL</code>\n"
        f"<b>Auto-Sell:</b>        {'🟢 ON' if s.auto_sell else '🔴 OFF'}\n"
        f"<b>Blacklist:</b>        <code>{len(s.blacklist or [])} tokens</code>\n\n"
        "<i>Mirror profitable wallets at warp speed.</i>"
    )

    await callback.message.answer(
        text=text,
        parse_mode="HTML",
        reply_markup=copytrade_settings_keyboard(
            str(s.copy_size_sol),
            str(s.max_position_sol),
            s.auto_sell,
        ),
    )


@router.callback_query(F.data == "ct:auto_sell_toggle")
async def cb_auto_sell_toggle(callback: CallbackQuery) -> None:
    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_copytrade(callback.from_user.id)
        s.auto_sell = not s.auto_sell
        label = "🟢 ON" if s.auto_sell else "🔴 OFF"
    await callback.answer(f"Auto-Sell: {label}", show_alert=False)


# ── NOTIFICATIONS ─────────────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:notifications")
async def cb_notification_settings(callback: CallbackQuery) -> None:
    await callback.answer()
    user_id = callback.from_user.id

    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_notifications(user_id)

    text = (
        "🔔 <b>NOTIFICATION SETTINGS</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Configure which alerts Warp Bot fires to your terminal.\n"
        "Green = active. Red = muted.\n\n"
        "<i>Tap to toggle each alert type:</i>"
    )

    await callback.message.answer(
        text=text,
        parse_mode="HTML",
        reply_markup=notifications_keyboard(
            s.whale_alerts, s.dev_sell_alerts, s.migration_alerts,
            s.sniper_alerts, s.execution_alerts,
        ),
    )


async def _toggle_notification(callback: CallbackQuery, field: str) -> None:
    async with get_db_session() as session:
        repo = SettingsRepository(session)
        s = await repo.get_or_create_notifications(callback.from_user.id)
        current = getattr(s, field)
        setattr(s, field, not current)
        new_val = not current
    label = "🟢 ON" if new_val else "🔴 OFF"
    await callback.answer(f"{field.replace('_', ' ').title()}: {label}", show_alert=False)


@router.callback_query(F.data == "notif:whale")
async def cb_notif_whale(cb: CallbackQuery) -> None:
    await _toggle_notification(cb, "whale_alerts")

@router.callback_query(F.data == "notif:dev_sell")
async def cb_notif_dev_sell(cb: CallbackQuery) -> None:
    await _toggle_notification(cb, "dev_sell_alerts")

@router.callback_query(F.data == "notif:migration")
async def cb_notif_migration(cb: CallbackQuery) -> None:
    await _toggle_notification(cb, "migration_alerts")

@router.callback_query(F.data == "notif:sniper")
async def cb_notif_sniper(cb: CallbackQuery) -> None:
    await _toggle_notification(cb, "sniper_alerts")

@router.callback_query(F.data == "notif:execution")
async def cb_notif_execution(cb: CallbackQuery) -> None:
    await _toggle_notification(cb, "execution_alerts")


# ── SECURITY ──────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:security")
async def cb_security_settings(callback: CallbackQuery) -> None:
    await callback.answer()
    text = (
        "🔐 <b>SECURITY CENTER</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Your security is non-negotiable.\n\n"
        "<b>⚠️ Core Principles:</b>\n"
        "  · Your private key = full wallet control\n"
        "  · Warp Bot will <b>never</b> ask for your key\n"
        "  · Anyone who does is a scammer\n"
        "  · Store keys offline — hardware wallet preferred\n\n"
        "<i>Select a security action below:</i>"
    )
    await callback.message.answer(
        text=text,
        parse_mode="HTML",
        reply_markup=security_keyboard(),
    )


@router.callback_query(F.data == "security:export_key")
async def cb_export_key_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(SettingsState.awaiting_key_export_confirm)
    await callback.message.answer(
        "🔑 <b>PRIVATE KEY EXPORT</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "⚠️ <b>CRITICAL WARNING</b>\n\n"
        "Your private key grants full, permanent access to all funds.\n\n"
        "  · Never share it with anyone\n"
        "  · Never enter it on any website\n"
        "  · Warp support will never ask for it\n\n"
        "Type <code>CONFIRM EXPORT</code> to reveal your key.\n"
        "This action is logged.",
        parse_mode="HTML",
    )


@router.message(StateFilter(SettingsState.awaiting_key_export_confirm))
async def handle_key_export_confirm(message: Message, state: FSMContext) -> None:
    await state.clear()
    if (message.text or "").strip().upper() != "CONFIRM EXPORT":
        await message.answer("❌ Export cancelled.")
        return

    raw_key = await UserService.export_private_key(message.from_user.id)
    if not raw_key:
        await message.answer("⚠️ No wallet found.")
        return

    # Send key in a self-delete-worthy message
    key_msg = await message.answer(
        f"🔑 <b>PRIVATE KEY</b>\n\n"
        f"<code>{raw_key}</code>\n\n"
        f"⚠️ Save this immediately. Delete this message after copying.\n"
        f"<i>This is your only access to this wallet's funds.</i>",
        parse_mode="HTML",
    )
    logger.warning("private_key_displayed", user_id=message.from_user.id)


@router.callback_query(F.data == "security:notice")
async def cb_security_notice(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        "🛡 <b>WARP BOT SECURITY NOTICE</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Warp Bot will NEVER:</b>\n"
        "  · Ask for your private key\n"
        "  · Ask for your seed phrase\n"
        "  · Direct you to external websites to verify\n"
        "  · Request SOL payments to unlock features\n\n"
        "<b>Always verify:</b>\n"
        "  · You are talking to @WarpBotOfficial\n"
        "  · URLs match warpbot.io exactly\n"
        "  · Anti-phishing code matches your setting\n\n"
        f"<b>Official support:</b> {settings.support_username}",
        parse_mode="HTML",
        reply_markup=back_only_keyboard("menu:settings"),
    )


@router.callback_query(F.data == "security:antiphishing")
async def cb_antiphishing(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.answer(
        "🔒 <b>ANTI-PHISHING CODE</b>\n\n"
        "Set a personal code that Warp Bot includes in every official message.\n"
        "If a message doesn't have your code — it's a phishing attempt.\n\n"
        "<i>Anti-phishing code configuration coming in V1.1</i>",
        parse_mode="HTML",
        reply_markup=back_only_keyboard("settings:security"),
    )


@router.callback_query(F.data == "security:session_lock")
async def cb_session_lock(callback: CallbackQuery) -> None:
    await callback.answer("🔒 Session lock coming in V1.1", show_alert=True)


# ── RESET WALLET ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == "security:reset_wallet")
async def cb_reset_wallet_step1(callback: CallbackQuery) -> None:
    await callback.answer()
    user_id = callback.from_user.id
    wallet = await UserService.get_primary_wallet(user_id)
    short = (
        f"{wallet.public_key[:6]}...{wallet.public_key[-6:]}" if wallet else "no wallet"
    )
    await callback.message.answer(
        "♻️ <b>RESET WALLET</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🛑 <b>READ THIS CAREFULLY — THIS CANNOT BE UNDONE</b>\n\n"
        f"Current wallet: <code>{short}</code>\n\n"
        "If you continue, Warp will:\n"
        "  · Disconnect your current wallet from this account\n"
        "  · Generate a brand-new Solana wallet and make it your primary\n"
        "  · Show the new private key <b>once</b> — save it immediately\n\n"
        "<b>⚠️ Funds in the old wallet will NOT move automatically.</b>\n"
        "Anything left in the old wallet is only recoverable if you previously "
        "exported its private key. We cannot recover it for you.\n\n"
        "<b>Before you continue:</b>\n"
        "  1. Move your SOL and tokens out of the old wallet, OR\n"
        "  2. Export and back up the old private key first\n\n"
        "Tap below if you understand and want to proceed.",
        parse_mode="HTML",
        reply_markup=reset_wallet_confirm_keyboard(),
    )


@router.callback_query(F.data == "security:reset_cancel")
async def cb_reset_wallet_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer("Cancelled — your wallet is unchanged.", show_alert=False)
    await callback.message.answer(
        "✅ Reset cancelled. Your wallet is unchanged.",
        reply_markup=security_keyboard(),
    )


@router.callback_query(F.data == "security:reset_step2")
async def cb_reset_wallet_step2(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(SettingsState.awaiting_reset_wallet_confirm)
    await callback.message.answer(
        "🛑 <b>FINAL CONFIRMATION</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "To reset your wallet, type the following <b>exactly</b>:\n\n"
        "<code>RESET MY WALLET</code>\n\n"
        "Anything else cancels the action.",
        parse_mode="HTML",
    )


@router.message(StateFilter(SettingsState.awaiting_reset_wallet_confirm))
async def handle_reset_wallet_confirm(message: Message, state: FSMContext) -> None:
    await state.clear()
    if (message.text or "").strip().upper() != "RESET MY WALLET":
        await message.answer("❌ Reset cancelled — your wallet is unchanged.")
        return

    new_wallet = await UserService.reset_wallet(message.from_user.id)
    await message.answer(
        "🚨 <b>NEW WALLET — SAVE THIS PRIVATE KEY NOW</b> 🚨\n"
        "<i>Shown only this once.</i>\n\n"
        "<b>🔐 Private key</b> (tap to copy)\n"
        f"<code>{new_wallet.private_key_b58}</code>\n\n"
        "<b>━ Wallet details ━</b>\n"
        "🔑 <b>Address</b> (tap to copy)\n"
        f"<code>{new_wallet.public_key}</code>\n\n"
        "<b>━ Reminders ━</b>\n"
        "• Format: 64-byte base58 — Phantom / Solflare / Backpack / Solana CLI\n"
        "• Anyone with this key controls the wallet — keep it offline\n"
        "• Your old wallet is no longer linked to this account\n\n"
        "Use /menu when you're done saving the key.",
        parse_mode="HTML",
    )
    logger.warning("wallet_reset_completed", user_id=message.from_user.id)
