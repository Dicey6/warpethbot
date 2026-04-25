#!/usr/bin/env bash
# ==============================================================================
#  Warp Bot — Deploy Script
#  Pull latest code, install deps, run migrations, restart service.
#  Usage: bash scripts/deploy.sh [branch]
# ==============================================================================
set -euo pipefail

BOT_DIR="/opt/warpbot"
BOT_USER="warpbot"
BRANCH="${1:-main}"
VENV="${BOT_DIR}/venv"

echo "⚡ Warp Bot Deploy — Branch: ${BRANCH}"
echo "======================================="

cd "${BOT_DIR}"

# Pull latest
git fetch origin
git checkout "${BRANCH}"
git pull origin "${BRANCH}"
echo "✅ Code updated"

# Install / update dependencies
sudo -u "${BOT_USER}" "${VENV}/bin/pip" install -r requirements.txt --quiet
echo "✅ Dependencies installed"

# Run migrations
sudo -u "${BOT_USER}" "${VENV}/bin/alembic" upgrade head
echo "✅ Database migrations applied"

# Restart service (systemd handles graceful shutdown)
systemctl restart warpbot
sleep 3

# Health check
if systemctl is-active --quiet warpbot; then
    echo ""
    echo "✅ Warp Bot is running at warp speed"
    echo "   Logs: journalctl -u warpbot -f"
else
    echo "❌ Warp Bot failed to start"
    journalctl -u warpbot -n 30 --no-pager
    exit 1
fi
