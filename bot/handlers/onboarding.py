"""
Warp Bot — Onboarding Handler
Wallet generation, private key reveal, fund prompts, and main menu entry.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.types import CallbackQuery

from bot.config import settings
from bot.config.logging_config import get_logger
from bot.keyboards.onboarding import wallet_saved_keyboard, fund_wallet_keyboard
from bot.keyboards.main_menu import main_menu_keyboard
from bot.services.user_service import UserService
from bot.utils.formatters import fmt_sol
from bot.utils.nav import replace

router = Router(name="onboarding")
logger = get_logger(__name__)


WALLET_REVEAL_TEXT = (
    "🚨 <b>SAVE THIS PRIVATE KEY NOW</b> 🚨\n"
    "<i>Shown only this once. Copy it before you scroll past.</i>\n\n"
    "<b>🔐 Private key</b> (tap to copy)\n"
    "<code>{private_key}</code>\n\n"
    "<b>━ How to save it ━</b>\n"
    "• Tap the key above to copy, then paste it into a password manager, encrypted note, or write it on paper\n"
    "• Format: 64-byte secret in base58 — works in Phantom, Solflare, Backpack and the Solana CLI\n"
    "• Anyone with this key has <b>permanent</b> control of the wallet\n"
    "• We will <b>never</b> ask for it — anyone who does is a scam\n"
    "• Even we cannot recover it for you if you lose it\n\n"
    "<b>━ Wallet details ━</b>\n"
    "🔑 <b>Address</b> (tap to copy)\n"
    "<code>{public_key}</code>\n\n"
    "💰 <b>Balance:</b> <code>0.00 SOL</code>\n\n"
    "✅ Once your key is saved, tap <b>I Have Saved It</b> below to continue."
)

FUND_WALLET_TEXT = (
    "💳 <b>Fund your Warp wallet</b>\n\n"
    "Send SOL to your wallet address below. Once the transfer confirms on-chain "
    "(usually under 30 seconds), your balance updates automatically.\n\n"
    "<b>📥 Deposit address</b> (tap to copy)\n"
    "<code>{public_key}</code>\n\n"
    "<b>💰 Current balance:</b> <code>0.00 SOL</code>\n\n"
    "<b>━ Tips ━</b>\n"
    "• Recommended minimum: <b>0.1 SOL</b> (covers swaps + network fees)\n"
    "• Only send <b>SOL or SPL tokens</b> — never tokens from other chains\n"
    "• Tap <b>🔄 Check Balance</b> after sending to refresh"
)

MAIN_MENU_HEADER = (
    "⚡ <b>Warp Bot — Home</b>\n"
    "<i>Solana · self-custodial · light-speed</i>\n\n"
    "🔑 <b>Wallet:</b> <code>{short_address}</code>\n"
    "💰 <b>Balance:</b> <code>{balance}</code>\n\n"
    "Choose an action below 👇"
)


@router.callback_query(F.data == "onboard:continue")
async def cb_onboard_continue(callback: CallbackQuery) -> None:
    """Generate wallet and display private key for one-time backup."""
    await callback.answer("⚡ Generating your warp wallet...")
    user_id = callback.from_user.id

    try:
        generated, wallet = await UserService.provision_wallet(user_id)
    except Exception as exc:
        logger.error("wallet_provision_failed", user_id=user_id, error=str(exc))
        await callback.message.answer(
            "⚠️ Failed to generate wallet. Please try again or contact support."
        )
        return

    text = WALLET_REVEAL_TEXT.format(
        public_key=generated.public_key,
        private_key=generated.private_key_b58,
    )

    await replace(callback, text=text, reply_markup=wallet_saved_keyboard())
    logger.info("wallet_revealed", user_id=user_id)


@router.callback_query(F.data == "onboard:key_saved")
async def cb_key_saved(callback: CallbackQuery) -> None:
    """User confirms they've saved their private key."""
    await callback.answer("✅ Key confirmed — you're secured.")
    await UserService.confirm_key_saved(callback.from_user.id)

    wallet = await UserService.get_primary_wallet(callback.from_user.id)
    addr = wallet.public_key if wallet else "N/A"

    await replace(
        callback,
        text=(
            "✅ <b>Key saved.</b>\n"
            "<i>Your wallet is now secured.</i>\n\n"
            f"🔑 <b>Wallet:</b> <code>{addr}</code>\n"
            "💰 <b>Balance:</b> <code>0.00 SOL</code>\n\n"
            "Next step: fund your wallet to start trading, or open Home to "
            "explore the bot."
        ),
        reply_markup=wallet_saved_keyboard(),
    )


@router.callback_query(F.data == "onboard:fund")
async def cb_fund_wallet(callback: CallbackQuery) -> None:
    """Show funding instructions."""
    await callback.answer()
    wallet = await UserService.get_primary_wallet(callback.from_user.id)
    pub_key = wallet.public_key if wallet else "Wallet not found"

    await replace(
        callback,
        text=FUND_WALLET_TEXT.format(public_key=pub_key),
        reply_markup=fund_wallet_keyboard(pub_key),
    )


@router.callback_query(F.data == "onboard:check_balance")
async def cb_check_balance(callback: CallbackQuery) -> None:
    """Refresh balance check during onboarding."""
    await callback.answer("⚡ Scanning the chain at warp speed...")
    balance = await UserService.refresh_balance(callback.from_user.id)

    if balance > 0:
        await replace(
            callback,
            text=(
                f"🟢 <b>Funds detected.</b>\n\n"
                f"💰 <b>New balance:</b> <code>{fmt_sol(balance)}</code>\n\n"
                f"You're cleared for launch — opening Home…"
            ),
            reply_markup=main_menu_keyboard(),
        )
        await UserService.complete_onboarding(callback.from_user.id)
    else:
        await replace(
            callback,
            text=(
                "⏳ <b>No funds detected yet.</b>\n\n"
                "Solana transfers usually confirm in under 30 seconds. Tap "
                "<b>🔄 Check Balance</b> again once your transfer confirms."
            ),
            reply_markup=fund_wallet_keyboard(""),
        )


@router.callback_query(F.data == "onboard:main_menu")
async def cb_go_main_menu(callback: CallbackQuery) -> None:
    """Skip to main menu without funding."""
    await callback.answer("🚀 Engaging warp drive...")
    await UserService.complete_onboarding(callback.from_user.id)

    wallet = await UserService.get_primary_wallet(callback.from_user.id)
    balance = await UserService.get_sol_balance(callback.from_user.id)

    short_addr = (
        f"{wallet.public_key[:4]}...{wallet.public_key[-4:]}" if wallet else "N/A"
    )

    await replace(
        callback,
        text=MAIN_MENU_HEADER.format(
            short_address=short_addr,
            balance=fmt_sol(balance),
        ),
        reply_markup=main_menu_keyboard(),
    )
