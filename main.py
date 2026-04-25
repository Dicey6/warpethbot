"""
Warp Bot — Main Entry Point
Production-grade startup with full lifecycle management.
"""
from __future__ import annotations

import asyncio
import signal
import sys
from typing import NoReturn

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeDefault

from bot.config import settings
from bot.config.logging_config import configure_logging, get_logger
from bot.database.engine import init_db, close_db
from bot.handlers import get_all_routers
from bot.middleware import ThrottleMiddleware, UserContextMiddleware, LoggingMiddleware
from bot.services.redis_service import close_redis, ping_redis, redis_client
from bot.scanner.dexscreener import dexscreener_client

configure_logging()
logger = get_logger(__name__)


async def create_bot() -> Bot:
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


async def create_dispatcher() -> Dispatcher:
    # Use Redis FSM storage in production, fallback to memory
    redis_ok = await ping_redis()
    if redis_ok:
        storage = RedisStorage(redis=redis_client)
        logger.info("fsm_storage", backend="redis")
    else:
        storage = MemoryStorage()
        logger.warning("fsm_storage", backend="memory", reason="Redis unavailable")

    dp = Dispatcher(storage=storage)

    # ── Middleware (order matters — outermost first) ───────────────────────
    dp.update.outer_middleware(LoggingMiddleware())
    dp.update.outer_middleware(UserContextMiddleware())
    dp.message.middleware(ThrottleMiddleware())

    # ── Routers ────────────────────────────────────────────────────────────
    for router in get_all_routers():
        dp.include_router(router)
        logger.info("router_registered", name=router.name)

    return dp


async def on_startup(bot: Bot) -> None:
    logger.info("warp_bot_starting", version=settings.bot_version)

    # Database
    await init_db()
    logger.info("database_ready")

    # Redis
    redis_ok = await ping_redis()
    logger.info("redis_status", ok=redis_ok)

    # Notify admins
    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(
                admin_id,
                f"⚡ <b>Warp Bot v{settings.bot_version} — Online</b>\n\n"
                f"All systems nominal. Trading at light speed.",
            )
        except Exception:
            pass

    # Register the slash-command menu shown in Telegram's bottom bar
    await bot.set_my_commands(
        commands=[
            BotCommand(command="start",   description="⚡ Launch Warp Bot"),
            BotCommand(command="menu",    description="🧭 Open the trading terminal"),
            BotCommand(command="scan",    description="📡 Scan a token (paste a contract)"),
            BotCommand(command="wallet",  description="🔑 Show your wallet"),
            BotCommand(command="balance", description="💰 Refresh SOL balance"),
            BotCommand(command="support", description="🛟 Get help"),
        ],
        scope=BotCommandScopeDefault(),
    )

    me = await bot.get_me()
    logger.info("bot_identity", username=me.username, id=me.id)
    logger.info("warp_bot_ready", username=me.username)


async def on_shutdown(bot: Bot) -> None:
    logger.info("warp_bot_shutting_down")

    await close_db()
    await close_redis()
    await dexscreener_client.close()

    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(admin_id, "🔴 <b>Warp Bot — Offline</b>")
        except Exception:
            pass

    await bot.session.close()
    logger.info("warp_bot_shutdown_complete")


async def main() -> NoReturn:
    bot = await create_bot()
    dp = await create_dispatcher()

    dp.shutdown.register(lambda: on_shutdown(bot))

    # Graceful shutdown on SIGTERM / SIGINT (systemd compatible)
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(dp.stop_polling()))

    await on_startup(bot)

    logger.info("starting_polling")
    await dp.start_polling(
        bot,
        allowed_updates=dp.resolve_used_update_types(),
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("warp_bot_stopped")
        sys.exit(0)
