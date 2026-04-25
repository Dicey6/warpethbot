# ⚡ Warp Bot — Deployment & Operations Guide

> Trade at the speed of light.

---

## Architecture Overview

```
warpbot/
├── main.py                          # Entry point — polling loop, lifecycle
├── bot/
│   ├── config/
│   │   ├── settings.py              # Pydantic-settings env config
│   │   └── logging_config.py        # Structured JSON logging
│   ├── database/
│   │   ├── engine.py                # Async SQLAlchemy engine + session factory
│   │   ├── models.py                # ORM models (User, Wallet, Settings, etc.)
│   │   ├── repository.py            # All DB queries isolated here
│   │   └── migrations/              # Alembic async migrations
│   ├── handlers/
│   │   ├── start.py                 # /start welcome screen
│   │   ├── onboarding.py            # Wallet generation + key reveal
│   │   ├── main_menu.py             # Dashboard, refresh, support
│   │   ├── scanner.py               # Token scanner (LIVE — Dexscreener)
│   │   ├── features.py              # All gated V1 feature screens
│   │   ├── settings_handler.py      # Advanced settings system
│   │   └── admin.py                 # Admin commands
│   ├── keyboards/
│   │   ├── main_menu.py             # Main terminal keyboard
│   │   ├── onboarding.py            # Welcome + wallet reveal buttons
│   │   ├── feature_gate.py          # Reusable Fund/Refresh/Back
│   │   ├── scanner.py               # Buy/Sell/Slippage trading panel
│   │   └── settings.py              # Full settings keyboard hierarchy
│   ├── middleware/
│   │   ├── throttle.py              # Redis rate limiting
│   │   ├── user_context.py          # Auto-upsert user on every update
│   │   └── logging_middleware.py    # Request timing + structured logs
│   ├── services/
│   │   ├── user_service.py          # User + wallet business logic
│   │   ├── scanner_service.py       # Scan orchestration + message formatting
│   │   └── redis_service.py         # Redis singleton
│   ├── wallet/
│   │   ├── generator.py             # Ed25519 keypair generation + RPC balance
│   │   └── crypto.py                # AES-256-GCM encryption at rest
│   ├── scanner/
│   │   └── dexscreener.py           # Dexscreener API client
│   └── utils/
│       ├── formatters.py            # Number/address formatting helpers
│       └── validators.py            # Input validation
├── deploy/
│   ├── warpbot.service              # systemd unit
│   └── nginx.conf                   # Reverse proxy (webhook mode)
└── scripts/
    ├── setup.sh                     # Full VPS bootstrap
    ├── deploy.sh                    # Zero-downtime deploy
    └── generate_key.py              # AES-256 key generator
```

---

## Quick Start (Local Dev)

### 1. Prerequisites
- Python 3.11+
- PostgreSQL 15+
- Redis 7+

### 2. Clone and configure
```bash
git clone https://github.com/yourorg/warpbot.git
cd warpbot
cp .env.example .env
```

### 3. Generate encryption key
```bash
python scripts/generate_key.py
# Paste the output into ENCRYPTION_KEY in .env
```

### 4. Fill .env values
```
BOT_TOKEN=          # From @BotFather
ADMIN_IDS=          # Your Telegram user ID
DATABASE_URL=       # PostgreSQL connection string
REDIS_URL=          # Redis connection string
ENCRYPTION_KEY=     # 64-char hex from step 3
```

### 5. Install dependencies
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 6. Initialize database
```bash
alembic upgrade head
# Or for first-time setup (creates all tables directly):
python -c "import asyncio; from bot.database.engine import init_db; asyncio.run(init_db())"
```

### 7. Run
```bash
python main.py
```

---

## VPS Deployment (Ubuntu 22.04)

### 1. Bootstrap server
```bash
git clone https://github.com/yourorg/warpbot.git /tmp/warpbot
cd /tmp/warpbot
sudo bash scripts/setup.sh
```

This installs: Python 3.11, PostgreSQL, Redis, Nginx, fail2ban, UFW firewall.

### 2. Deploy code
```bash
cp -r /tmp/warpbot/* /opt/warpbot/
cd /opt/warpbot
cp .env.example .env
# Edit .env with production values
nano .env
```

### 3. Install Python dependencies
```bash
sudo -u warpbot /opt/warpbot/venv/bin/pip install -r requirements.txt
```

### 4. Run database migrations
```bash
sudo -u warpbot /opt/warpbot/venv/bin/alembic upgrade head
```

### 5. Start the service
```bash
systemctl start warpbot
systemctl status warpbot
```

### 6. View logs
```bash
# Live log stream
journalctl -u warpbot -f

# Structured log file
tail -f /var/log/warpbot/bot.log
```

### 7. Future deploys
```bash
cd /opt/warpbot
sudo bash scripts/deploy.sh main
```

---

## Zero-Downtime Deploy Flow

```
git pull → pip install → alembic upgrade → systemctl restart
```

systemd `Restart=always` with `RestartSec=5` ensures automatic recovery from any crash.

---

## Environment Variables Reference

| Variable | Required | Description |
|---|---|---|
| `BOT_TOKEN` | ✅ | Telegram bot token from @BotFather |
| `ADMIN_IDS` | ✅ | Comma-separated Telegram admin user IDs |
| `DATABASE_URL` | ✅ | PostgreSQL asyncpg connection URL |
| `REDIS_URL` | ✅ | Redis connection URL |
| `ENCRYPTION_KEY` | ✅ | 64-char hex AES-256 key for private key encryption |
| `SOLANA_RPC_URL` | ✅ | Solana RPC endpoint (use Helius/QuickNode in prod) |
| `BOT_USERNAME` | ✅ | Bot username (for referral links) |
| `SUPPORT_USERNAME` | — | @handle for support link |
| `TRADING_FEE_BPS` | — | Trading fee in basis points (100 = 1%) |
| `REFERRAL_FEE_BPS` | — | Referral share in basis points |
| `LOG_LEVEL` | — | INFO / DEBUG / WARNING |

---

## Security Checklist

- [ ] `ENCRYPTION_KEY` is 32 bytes (64 hex chars), random, stored offline
- [ ] `.env` is not committed to git (`.gitignore` enforced)
- [ ] PostgreSQL is bound to localhost only
- [ ] Redis is bound to localhost only and has `requirepass` set
- [ ] UFW firewall only exposes 22, 80, 443
- [ ] Bot runs as unprivileged `warpbot` system user
- [ ] `ProtectSystem=strict` in systemd unit
- [ ] Private key export is logged with `user_id`
- [ ] Rate limiting active via Redis throttle middleware

---

## V2 Roadmap — What's Pre-Wired

The architecture is deliberately built to accommodate V2 features with minimal refactoring:

| Module | Status | V2 Work |
|---|---|---|
| `bot/trading/` | Stub | Jupiter swap execution via API |
| `bot/sniper/` | Stub | WebSocket listener for new pools |
| `bot/copytrade/` | Stub | Wallet monitoring via RPC subscriptions |
| `bot/orders/` | Stub | Background task runner for limit/DCA orders |
| `bot/portfolio/` | Stub | Token balance aggregation via RPC |

---

## Production RPC Recommendation

The default Solana RPC (`api.mainnet-beta.solana.com`) has aggressive rate limits and high latency. For production, use a dedicated RPC:

- **Helius** — https://helius.xyz (recommended, Solana-native)
- **QuickNode** — https://quicknode.com
- **Triton** — https://triton.one

Set `SOLANA_RPC_URL` in `.env` to your paid endpoint.

---

*⚡ Warp Bot — Trade at the speed of light.*
