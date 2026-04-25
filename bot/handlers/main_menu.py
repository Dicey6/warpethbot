"""
Warp Bot — Main Menu Handler
Dashboard entry, refresh, back navigation, and support.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from bot.config import settings
from bot.config.logging_config import get_logger
from bot.keyboards.main_menu import main_menu_keyboard
from bot.services.user_service import UserService
from bot.utils.formatters import fmt_sol
from bot.utils.nav import replace

router = Router(name="main_menu")
logger = get_logger(__name__)


MENU_TEXT = (
    "⚡ <b>Warp Bot — Home</b>\n"
    "<i>Solana · self-custodial · light-speed</i>\n\n"
    "🔑 <b>Wallet:</b> <code>{short_address}</code>\n"
    "💰 <b>Balance:</b> <code>{balance}</code>\n\n"
    "Choose an action below 👇\n"
    "<i>Tip: paste any Solana contract address here anytime to scan it instantly.</i>"
)

SUPPORT_TEXT = (
    "🛟 <b>Warp Bot Support</b>\n\n"
    "Need help, found a bug, or want to suggest a feature? Reach out:\n\n"
    "📬 <b>Support:</b>  {support}\n"
    "📖 <b>Docs:</b>     {docs}\n"
    "🐦 <b>Twitter:</b>  {twitter}\n"
    "🌐 <b>Website:</b>  {website}\n\n"
    "<b>━ Security reminder ━</b>\n"
    "⚠️ Warp Bot support will <b>never</b> ask for your private key, seed phrase, "
    "or to send funds anywhere. Anyone who does is a scammer impersonating us."
)


async def _render_main_menu(user_id: int) -> tuple[str, object]:
    """Build menu text and keyboard for any user."""
    wallet = await UserService.get_primary_wallet(user_id)
    balance = await UserService.get_sol_balance(user_id)
    short_addr = (
        f"{wallet.public_key[:4]}...{wallet.public_key[-4:]}" if wallet else "No wallet"
    )
    text = MENU_TEXT.format(
        short_address=short_addr,
        balance=fmt_sol(balance),
    )
    return text, main_menu_keyboard()


@router.message(Command("menu"))
async def cmd_menu(message: Message) -> None:
    text, kb = await _render_main_menu(message.from_user.id)
    await message.answer(text=text, parse_mode="HTML", reply_markup=kb)


@router.message(Command("wallet"))
async def cmd_wallet(message: Message) -> None:
    wallet = await UserService.get_primary_wallet(message.from_user.id)
    if not wallet:
        await message.answer("⚠️ No wallet yet. Send /start to create one.", parse_mode="HTML")
        return
    balance = await UserService.get_sol_balance(message.from_user.id)
    await message.answer(
        f"🔑 <b>Your Warp wallet</b>\n"
        f"<code>{wallet.public_key}</code>\n\n"
        f"💰 <b>Balance:</b> <code>{fmt_sol(balance)}</code>\n\n"
        f"<i>To export your private key, open Settings → Security → Export Key.</i>",
        parse_mode="HTML",
    )


@router.message(Command("balance"))
async def cmd_balance(message: Message) -> None:
    balance = await UserService.refresh_balance(message.from_user.id)
    await message.answer(f"💰 <b>Balance:</b> <code>{fmt_sol(balance)}</code>", parse_mode="HTML")


@router.message(Command("support"))
async def cmd_support(message: Message) -> None:
    await message.answer(
        SUPPORT_TEXT.format(
            support=settings.support_username,
            docs=settings.docs_url,
            twitter=settings.twitter_url,
            website=settings.website_url,
        ),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )


@router.callback_query(F.data == "menu:back")
async def cb_menu_back(callback: CallbackQuery) -> None:
    await callback.answer()
    text, kb = await _render_main_menu(callback.from_user.id)
    await replace(callback, text=text, reply_markup=kb)


@router.callback_query(F.data == "menu:refresh")
async def cb_menu_refresh(callback: CallbackQuery) -> None:
    await callback.answer("⚡ Syncing…")

    balance = await UserService.refresh_balance(callback.from_user.id)
    wallet = await UserService.get_primary_wallet(callback.from_user.id)
    short_addr = (
        f"{wallet.public_key[:4]}...{wallet.public_key[-4:]}" if wallet else "No wallet"
    )

    text = MENU_TEXT.format(
        short_address=short_addr,
        balance=fmt_sol(balance),
    )
    await replace(callback, text=text, reply_markup=main_menu_keyboard())


@router.callback_query(F.data == "action:refresh_balance")
async def cb_action_refresh(callback: CallbackQuery) -> None:
    await callback.answer("⚡ Scanning the chain...")
    balance = await UserService.refresh_balance(callback.from_user.id)
    if balance > 0:
        await callback.answer(f"✅ Balance: {fmt_sol(balance)}", show_alert=True)
    else:
        await callback.answer("⏳ Still at 0.00 SOL — wallet not yet funded.", show_alert=True)


@router.callback_query(F.data == "action:fund_wallet")
async def cb_action_fund(callback: CallbackQuery) -> None:
    await callback.answer()
    wallet = await UserService.get_primary_wallet(callback.from_user.id)
    pub_key = wallet.public_key if wallet else "Wallet not found"

    await replace(
        callback,
        text=(
            f"💳 <b>Fund your wallet</b>\n\n"
            f"Send SOL to:\n<code>{pub_key}</code>\n\n"
            f"⚡ Balance syncs instantly once confirmed."
        ),
    )


@router.callback_query(F.data == "menu:support")
async def cb_support(callback: CallbackQuery) -> None:
    await callback.answer()
    await replace(
        callback,
        text=SUPPORT_TEXT.format(
            support=settings.support_username,
            docs=settings.docs_url,
            twitter=settings.twitter_url,
            website=settings.website_url,
        ),
    )


@router.callback_query(F.data == "noop")
async def cb_noop(callback: CallbackQuery) -> None:
    """No-op handler for decorative section header buttons."""
    await callback.answer()
