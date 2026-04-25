"""
Warp Bot — Token Scanner Handler
Real-time token intelligence powered by Dexscreener.
Handles address input, scan display, and trading action routing.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import StateFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot.config.logging_config import get_logger
from bot.keyboards.scanner import scanner_result_keyboard
from bot.keyboards.feature_gate import back_only_keyboard
from bot.keyboards.main_menu import main_menu_keyboard
from bot.services.scanner_service import ScannerService
from bot.services.user_service import UserService
from bot.utils.validators import is_valid_solana_address
from bot.utils.formatters import fmt_sol
from bot.utils.nav import replace

router = Router(name="scanner")
logger = get_logger(__name__)


class ScannerState(StatesGroup):
    waiting_for_address = State()
    waiting_for_custom_buy = State()
    waiting_for_custom_slippage = State()


SCANNER_PROMPT_TEXT = (
    "📡 <b>Warp Token Scanner</b>\n"
    "<i>On-chain intelligence in under a second.</i>\n\n"
    "Paste any Solana contract address and Warp will return:\n\n"
    "💵 Price · 📊 MCap & FDV · 💧 Liquidity\n"
    "📈 Volume across 5m / 1h / 6h / 24h\n"
    "📉 Price change over the same windows\n"
    "🔄 Buy vs sell counts (1h)\n"
    "🚀 Launchpad (Pump.fun, Moonshot, …) and current DEX\n"
    "🛡 Risk score with security flags\n"
    "🔗 Verified socials and chart link\n\n"
    "<i>Tip: you can paste a contract anywhere in the chat — you don't need to "
    "open the scanner first.</i>"
)


async def _run_scan(message: Message, address: str) -> None:
    """Shared scan + render flow used by both the FSM handler and the global one."""
    scanning_msg = await message.answer(
        f"⚡ <b>Scanning…</b>\n<code>{address}</code>",
        parse_mode="HTML",
    )
    token = await ScannerService.scan_token(message.from_user.id, address)

    if not token:
        await scanning_msg.edit_text(
            "🔴 <b>No data for that contract.</b>\n\n"
            "It may have no active pair, be brand new, or the address is wrong.\n"
            "<i>Double-check on Solscan and try again.</i>",
            parse_mode="HTML",
            reply_markup=back_only_keyboard(),
        )
        return

    await scanning_msg.edit_text(
        text=ScannerService.format_scan_message(token),
        parse_mode="HTML",
        reply_markup=scanner_result_keyboard(
            contract_address=address,
            chart_url=token.chart_url,
        ),
        disable_web_page_preview=True,
    )


@router.callback_query(F.data == "menu:scanner")
async def cb_scanner_entry(callback: CallbackQuery, state: FSMContext) -> None:
    """Show scanner prompt and set FSM state to wait for address."""
    await callback.answer()
    await state.set_state(ScannerState.waiting_for_address)
    await replace(
        callback,
        text=SCANNER_PROMPT_TEXT,
        reply_markup=back_only_keyboard(),
    )


@router.message(Command("scan"))
async def cmd_scan(message: Message, state: FSMContext) -> None:
    """/scan [address] — scan inline if address is given, else prompt."""
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and is_valid_solana_address(parts[1].strip()):
        await state.clear()
        await _run_scan(message, parts[1].strip())
        return
    await state.set_state(ScannerState.waiting_for_address)
    await message.answer(
        SCANNER_PROMPT_TEXT, parse_mode="HTML", reply_markup=back_only_keyboard()
    )


@router.message(StateFilter(ScannerState.waiting_for_address))
async def handle_scanner_address(message: Message, state: FSMContext) -> None:
    """Receive contract address while in scanner state, run scan, display results."""
    address = (message.text or "").strip()

    if not is_valid_solana_address(address):
        await message.answer(
            "⚠️ <b>Invalid address.</b>\n"
            "Paste a valid Solana contract (base58, 32–44 chars).",
            parse_mode="HTML",
        )
        return

    await state.update_data(last_scanned=address)
    await state.clear()
    await _run_scan(message, address)


@router.message(StateFilter(None), F.text.regexp(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$"))
async def handle_address_anywhere(message: Message) -> None:
    """Detect a bare Solana contract address pasted anywhere — scan it instantly."""
    address = (message.text or "").strip()
    if not is_valid_solana_address(address):
        return
    await _run_scan(message, address)


@router.callback_query(F.data.startswith("scanner:rescan:"))
async def cb_rescan(callback: CallbackQuery, state: FSMContext) -> None:
    """Re-trigger a scan on an already-viewed token."""
    address = callback.data.split(":", 2)[2]
    await callback.answer("⚡ Rescanning...")

    token = await ScannerService.scan_token(callback.from_user.id, address)
    if not token:
        await callback.answer("🔴 Token data unavailable.", show_alert=True)
        return

    scan_text = ScannerService.format_scan_message(token)
    try:
        await callback.message.edit_text(
            text=scan_text,
            parse_mode="HTML",
            reply_markup=scanner_result_keyboard(address, token.chart_url),
            disable_web_page_preview=True,
        )
    except Exception:
        await callback.message.answer(
            text=scan_text,
            parse_mode="HTML",
            reply_markup=scanner_result_keyboard(address, token.chart_url),
            disable_web_page_preview=True,
        )


# ── Trade action callbacks (gated in V1) ─────────────────────────────────────

async def _trade_gate_response(callback: CallbackQuery, action: str) -> None:
    """Standard V1 gate for trade actions — shows balance + fund prompt."""
    balance = await UserService.get_sol_balance(callback.from_user.id)
    if balance > 0:
        await callback.answer(
            f"⚡ Executing {action}... (V1: swap engine coming soon)",
            show_alert=True,
        )
    else:
        await callback.answer(
            "💳 Fund your wallet to execute trades at warp speed.",
            show_alert=True,
        )


@router.callback_query(F.data.startswith("trade:buy:"))
async def cb_trade_buy(callback: CallbackQuery) -> None:
    parts = callback.data.split(":")
    # trade:buy:{address}:{amount}
    amount = parts[3] if len(parts) > 3 else "?"
    await _trade_gate_response(callback, f"buy {amount} SOL")


@router.callback_query(F.data.startswith("trade:buy_custom:"))
async def cb_trade_buy_custom(callback: CallbackQuery, state: FSMContext) -> None:
    address = callback.data.split(":", 2)[2]
    await callback.answer()
    await state.set_state(ScannerState.waiting_for_custom_buy)
    await state.update_data(trade_address=address)
    await callback.message.answer(
        "✏️ <b>Custom Buy Amount</b>\n\nEnter the SOL amount to buy:\n\n<i>Example:</i> <code>0.25</code>",
        parse_mode="HTML",
    )


@router.message(StateFilter(ScannerState.waiting_for_custom_buy))
async def handle_custom_buy_amount(message: Message, state: FSMContext) -> None:
    from bot.utils.validators import parse_sol_amount
    amount = parse_sol_amount(message.text or "")
    if not amount:
        await message.answer("⚠️ Invalid amount. Please enter a number like <code>0.5</code>", parse_mode="HTML")
        return
    data = await state.get_data()
    address = data.get("trade_address", "")
    balance = await UserService.get_sol_balance(message.from_user.id)
    await state.clear()
    if balance > 0:
        await message.answer(f"⚡ Buy order for <code>{amount} SOL</code> queued. (V1: swap engine coming soon)", parse_mode="HTML")
    else:
        await message.answer(
            f"💳 <b>Fund required.</b>\n\nYou need SOL in your wallet to buy <code>{amount} SOL</code> worth of tokens.\n\n<b>Balance:</b> <code>{fmt_sol(balance)}</code>",
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith("trade:sell:"))
async def cb_trade_sell(callback: CallbackQuery) -> None:
    parts = callback.data.split(":")
    pct = parts[3] if len(parts) > 3 else "?"
    await _trade_gate_response(callback, f"sell {pct}%")


@router.callback_query(F.data.startswith("slippage:"))
async def cb_slippage(callback: CallbackQuery, state: FSMContext) -> None:
    parts = callback.data.split(":")
    slippage_type = parts[1]
    address = parts[2] if len(parts) > 2 else ""

    if slippage_type == "custom":
        await callback.answer()
        await state.set_state(ScannerState.waiting_for_custom_slippage)
        await state.update_data(trade_address=address)
        await callback.message.answer(
            "✏️ <b>Custom Slippage</b>\n\nEnter slippage percentage:\n\n<i>Example:</i> <code>7.5</code>",
            parse_mode="HTML",
        )
    else:
        label = "Auto" if slippage_type == "auto" else f"{int(slippage_type)/100:.1f}%"
        await callback.answer(f"✅ Slippage set: {label}", show_alert=False)


@router.message(StateFilter(ScannerState.waiting_for_custom_slippage))
async def handle_custom_slippage(message: Message, state: FSMContext) -> None:
    from bot.utils.validators import parse_slippage
    bps = parse_slippage(message.text or "")
    if not bps:
        await message.answer("⚠️ Invalid slippage. Enter a value between <code>0.1</code> and <code>99.9</code>", parse_mode="HTML")
        return
    await state.clear()
    await message.answer(f"✅ Slippage set to <code>{bps / 100:.1f}%</code>", parse_mode="HTML")
