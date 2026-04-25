"""
Warp Bot — Admin Handler
Internal admin commands. Restricted to ADMIN_IDS in .env.
"""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.config import settings
from bot.config.logging_config import get_logger
from bot.database.engine import get_db_session
from bot.services.redis_service import ping_redis

router = Router(name="admin")
logger = get_logger(__name__)


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return  # Silent ignore — don't reveal admin existence

    await message.answer(
        "🛠 <b>WARP ADMIN PANEL</b>\n\n"
        "Available commands:\n"
        "  /stats — system statistics\n"
        "  /broadcast — send message to all users\n"
        "  /ban {user_id} — ban a user\n"
        "  /health — system health check\n",
        parse_mode="HTML",
    )


@router.message(Command("health"))
async def cmd_health(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return

    redis_ok = await ping_redis()

    db_ok = False
    try:
        async with get_db_session() as session:
            await session.execute(__import__("sqlalchemy", fromlist=["text"]).text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    await message.answer(
        f"🏥 <b>WARP SYSTEM HEALTH</b>\n\n"
        f"  Database:  {'🟢 OK' if db_ok else '🔴 DOWN'}\n"
        f"  Redis:     {'🟢 OK' if redis_ok else '🔴 DOWN'}\n"
        f"  Bot:       🟢 Running\n\n"
        f"  Version:   {settings.bot_version}\n"
        f"  Network:   {'Mainnet' if settings.is_production else 'Devnet/Other'}",
        parse_mode="HTML",
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return

    from sqlalchemy import func, select
    from bot.database.models import User, Wallet, TokenScan

    try:
        async with get_db_session() as session:
            user_count = (await session.execute(select(func.count(User.id)))).scalar()
            wallet_count = (await session.execute(select(func.count(Wallet.id)))).scalar()
            scan_count = (await session.execute(select(func.count(TokenScan.id)))).scalar()

        await message.answer(
            f"📊 <b>WARP STATS</b>\n\n"
            f"  Total Users:    <code>{user_count:,}</code>\n"
            f"  Wallets:        <code>{wallet_count:,}</code>\n"
            f"  Token Scans:    <code>{scan_count:,}</code>\n",
            parse_mode="HTML",
        )
    except Exception as exc:
        await message.answer(f"❌ Stats query failed: {exc}")


@router.message(Command("ban"))
async def cmd_ban(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return

    parts = (message.text or "").split()
    if len(parts) < 2:
        await message.answer("Usage: /ban {user_id}")
        return

    try:
        target_id = int(parts[1])
    except ValueError:
        await message.answer("Invalid user ID.")
        return

    from bot.database.models import User
    from sqlalchemy import select

    async with get_db_session() as session:
        result = await session.execute(select(User).where(User.id == target_id))
        user = result.scalar_one_or_none()
        if not user:
            await message.answer(f"User {target_id} not found.")
            return
        user.is_banned = True

    logger.warning("user_banned", admin_id=message.from_user.id, target_id=target_id)
    await message.answer(f"🚫 User {target_id} has been banned.")
