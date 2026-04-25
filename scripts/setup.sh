#!/usr/bin/env bash
# ==============================================================================
#  Warp Bot — VPS Setup Script
#  Tested on Ubuntu 22.04 LTS
#  Run as root: bash scripts/setup.sh
# ==============================================================================
set -euo pipefail

BOT_USER="warpbot"
BOT_DIR="/opt/warpbot"
LOG_DIR="/var/log/warpbot"
PYTHON_VERSION="3.11"
PG_DB="warpbot"
PG_USER="warpbot"

echo "⚡ Warp Bot — VPS Setup Starting"
echo "=================================="

# ── System packages ────────────────────────────────────────────────────────────
apt-get update -qq
apt-get install -y --no-install-recommends \
    python${PYTHON_VERSION} \
    python${PYTHON_VERSION}-venv \
    python3-pip \
    postgresql \
    postgresql-contrib \
    redis-server \
    nginx \
    certbot \
    python3-certbot-nginx \
    git \
    curl \
    htop \
    ufw \
    fail2ban

echo "✅ System packages installed"

# ── Firewall ───────────────────────────────────────────────────────────────────
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
echo "✅ Firewall configured"

# ── Bot user ───────────────────────────────────────────────────────────────────
if ! id "${BOT_USER}" &>/dev/null; then
    useradd --system --shell /bin/bash --create-home "${BOT_USER}"
    echo "✅ System user '${BOT_USER}' created"
fi

# ── Log directory ──────────────────────────────────────────────────────────────
mkdir -p "${LOG_DIR}"
chown "${BOT_USER}:${BOT_USER}" "${LOG_DIR}"
chmod 755 "${LOG_DIR}"
echo "✅ Log directory: ${LOG_DIR}"

# ── PostgreSQL ─────────────────────────────────────────────────────────────────
systemctl enable postgresql
systemctl start postgresql

PG_PASSWORD=$(openssl rand -hex 24)
sudo -u postgres psql <<-SQL
    DO \$\$ BEGIN
        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '${PG_USER}') THEN
            CREATE USER ${PG_USER} WITH PASSWORD '${PG_PASSWORD}';
        END IF;
    END \$\$;
    CREATE DATABASE IF NOT EXISTS ${PG_DB} OWNER ${PG_USER};
    GRANT ALL PRIVILEGES ON DATABASE ${PG_DB} TO ${PG_USER};
SQL

echo "✅ PostgreSQL database '${PG_DB}' ready"
echo "   PG Password: ${PG_PASSWORD}  ← Save this for .env"

# ── Redis ──────────────────────────────────────────────────────────────────────
# Bind to localhost only, enable persistence
sed -i 's/^bind .*/bind 127.0.0.1/' /etc/redis/redis.conf
sed -i 's/^# maxmemory .*/maxmemory 256mb/' /etc/redis/redis.conf
sed -i 's/^# maxmemory-policy .*/maxmemory-policy allkeys-lru/' /etc/redis/redis.conf
sed -i 's/^appendonly no/appendonly yes/' /etc/redis/redis.conf

systemctl enable redis-server
systemctl restart redis-server
echo "✅ Redis configured and running"

# ── Bot directory ─────────────────────────────────────────────────────────────
mkdir -p "${BOT_DIR}"
chown "${BOT_USER}:${BOT_USER}" "${BOT_DIR}"

# ── Python virtualenv ─────────────────────────────────────────────────────────
sudo -u "${BOT_USER}" python${PYTHON_VERSION} -m venv "${BOT_DIR}/venv"
echo "✅ Python venv created at ${BOT_DIR}/venv"

# ── systemd service ────────────────────────────────────────────────────────────
cp deploy/warpbot.service /etc/systemd/system/warpbot.service
systemctl daemon-reload
systemctl enable warpbot
echo "✅ systemd service registered"

# ── fail2ban ───────────────────────────────────────────────────────────────────
systemctl enable fail2ban
systemctl start fail2ban
echo "✅ fail2ban active"

echo ""
echo "══════════════════════════════════════════════════════"
echo "  ⚡ WARP BOT — VPS SETUP COMPLETE"
echo "══════════════════════════════════════════════════════"
echo ""
echo "  Next steps:"
echo "  1. Copy project files to ${BOT_DIR}/"
echo "  2. Copy .env.example to ${BOT_DIR}/.env and fill in values"
echo "  3. Use PostgreSQL password above in DATABASE_URL"
echo "  4. cd ${BOT_DIR} && sudo -u ${BOT_USER} venv/bin/pip install -r requirements.txt"
echo "  5. Run database migrations: sudo -u ${BOT_USER} venv/bin/alembic upgrade head"
echo "  6. systemctl start warpbot"
echo "  7. systemctl status warpbot"
echo ""
echo "  Logs: journalctl -u warpbot -f"
echo "        tail -f ${LOG_DIR}/bot.log"
echo ""
