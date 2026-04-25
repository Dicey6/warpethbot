# Warp Bot

Solana trading Telegram bot (aiogram + SQLAlchemy + PostgreSQL).

## Stack

- Python 3.11
- aiogram 3 (Telegram polling)
- SQLAlchemy async + asyncpg
- PostgreSQL (Replit-managed)
- Redis (optional — falls back to in-memory FSM if unavailable)

## Run

Workflow `Warp Bot` runs `python -u main.py`.

## Env

Secrets: `BOT_TOKEN`, `ADMIN_IDS`, `BOT_USERNAME`, `ENCRYPTION_KEY`, `DATABASE_URL` (Replit-managed), `REDIS_URL`, `LOG_FILE`.

`settings.py` auto-converts `postgresql://` to `postgresql+asyncpg://` for the async driver.
