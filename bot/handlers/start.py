"""
Warp Bot — /start Handler
Premium welcome screen with full feature showcase and Warp branding.
"""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import Message, FSInputFile
from pathlib import Path

from bot.config import settings
from bot.config.logging_config import get_logger
from bot.keyboards.onboarding import continue_keyboard
from bot.keyboards.main_menu import main_menu_keyboard
from bot.services.user_service import UserService
from bot.utils.formatters import fmt_sol

router = Router(name="start")
logger = get_logger(__name__)

WELCOME_TEXT = (
    "⚡ <b>Welcome to Warp Bot</b>\n"
    "<i>The fastest Solana trading bot on Telegram.</i>\n\n"
    "Warp gives you a self-custodial Solana wallet and a full on-chain trading "
    "suite — directly inside Telegram. No browser, no extension, no signups.\n\n"
    "<b>What you get</b>\n"
    "💰 <b>Buy & Sell</b> — sub-second swaps with MEV protection and smart slippage\n"
    "📡 <b>Token Scanner</b> — paste any contract for full price, liquidity, momentum & rug check\n"
    "🎯 <b>Snipers</b> — launch sniper and dev-wallet sniper with anti-rug filters\n"
    "🐋 <b>Copy Trade</b> — mirror profitable wallets in real time\n"
    "📉 <b>Limit Orders & DCA</b> — automated TP, SL, trailing stops and accumulation\n"
    "📊 <b>Portfolio</b> — live PNL, positions and realized gains\n"
    "🎁 <b>Rewards & Referrals</b> — fee rebates and commissions for every trader you bring\n\n"
    "<b>Your wallet, your keys</b> 🔐\n"
    "We generate a real Solana wallet for you and encrypt the private key with "
    "AES-256-GCM. You can export the key any time and import it into Phantom, "
    "Solflare or the Solana CLI — it is fully yours.\n\n"
    "Tap <b>Continue</b> to create your Warp wallet 🚀"
)


async def _handle_referral(user_id: int, command: CommandObject | None) -> None:
    """Process referral code from /start deep link if present."""
    if not command or not command.args:
        return
    try:
        referrer_id = int(command.args)
        if referrer_id != user_id:
            async with __import__("bot.database.engine", fromlist=["get_db_session"]).get_db_session() as session:
                from bot.database.repository import UserRepository, ReferralRepository
                user_repo = UserRepository(session)
                ref_repo = ReferralRepository(session)
                await user_repo.set_referred_by(user_id, referrer_id)
                await ref_repo.create_referral(referrer_id, user_id)
    except (ValueError, Exception):
        pass


HOME_TEXT = (
    "⚡ <b>Warp Bot — Home</b>\n"
    "<i>Welcome back, {first_name}.</i>\n\n"
    "🔑 <b>Wallet</b> (tap to copy)\n"
    "<code>{full_address}</code>\n\n"
    "💰 <b>Balance:</b> <code>{balance}</code>\n\n"
    "Choose an action below 👇\n"
    "<i>Tip: paste any Solana contract address here anytime to scan it instantly.</i>"
)


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject | None = None) -> None:
    user = message.from_user
    logger.info("start_command", user_id=user.id, username=user.username)

    # Upsert user (middleware handles this, but explicit here for clarity)
    db_user, is_new = await UserService.get_or_create_user(user)

    # Handle referral deep links
    if is_new:
        await _handle_referral(user.id, command)

    # ── Returning user with a wallet → go straight to Home ───────────
    existing_wallet = await UserService.get_primary_wallet(user.id)
    if existing_wallet is not None:
        balance = await UserService.get_sol_balance(user.id)
        await message.answer(
            text=HOME_TEXT.format(
                first_name=(user.first_name or "trader"),
                full_address=existing_wallet.public_key,
                balance=fmt_sol(balance),
            ),
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(),
        )
        return

    # ── First-time user → full welcome + wallet generation ───────────
    banner_path = Path(__file__).parent.parent / "media" / "welcome_banner.jpg"
    try:
        if banner_path.exists():
            await message.answer_photo(
                photo=FSInputFile(str(banner_path)),
                caption=WELCOME_TEXT,
                parse_mode="HTML",
                reply_markup=continue_keyboard(),
            )
        else:
            await message.answer(
                text=WELCOME_TEXT,
                parse_mode="HTML",
                reply_markup=continue_keyboard(),
            )
    except Exception as exc:
        logger.error("start_send_error", error=str(exc))
        await message.answer(
            text=WELCOME_TEXT,
            parse_mode="HTML",
            reply_markup=continue_keyboard(),
        )
