"""
Warp Bot — Scanner Service
Orchestrates token scanning and formats the on-chain intelligence report.
"""
from __future__ import annotations

from typing import Optional

from bot.config import settings
from bot.config.logging_config import get_logger
from bot.database.engine import get_db_session
from bot.database.repository import TokenScanRepository
from bot.scanner.dexscreener import dexscreener_client, TokenData
from bot.utils.formatters import (
    fmt_usd, fmt_sol_value, fmt_large, fmt_change, fmt_address, fmt_age, fmt_rug_score, esc
)

logger = get_logger(__name__)


def _pct(v: float) -> str:
    arrow = "▲" if v > 0 else ("▼" if v < 0 else "—")
    color = "🟢" if v > 0 else ("🔴" if v < 0 else "⚪")
    return f"{color}{arrow}{abs(v):.2f}%"


class ScannerService:

    @staticmethod
    async def scan_token(user_id: int, contract_address: str) -> Optional[TokenData]:
        """Fetch token data from Dexscreener, persist scan record, return data."""
        token = await dexscreener_client.fetch_token(contract_address)
        if not token:
            return None

        async with get_db_session() as session:
            repo = TokenScanRepository(session)
            await repo.save_scan(
                user_id=user_id,
                contract_address=contract_address,
                token_name=token.name,
                token_symbol=token.symbol,
                scan_data=token.raw,
            )

        logger.info(
            "token_scanned",
            user_id=user_id,
            symbol=token.symbol,
            address=contract_address[:8],
        )
        return token

    @staticmethod
    def format_scan_message(token: TokenData) -> str:
        """Build the Warp scan report — Trojan-style: dense, organized, no fluff."""
        sec = token.security
        soc = token.socials

        # ── Header ──────────────────────────────────────────────────
        pair_label = f"{token.symbol}/{token.quote_symbol}" if token.quote_symbol else token.symbol
        sol_px = token.sol_price_usd  # Decimal or None
        sol_ref = f"   ·   <i>SOL ≈ {fmt_usd(sol_px)}</i>" if sol_px else ""
        header = (
            f"⚡ <b>{esc(token.name)}</b> (<b>{esc(token.symbol)}</b>) · Solana{sol_ref}\n"
            f"<code>{token.contract_address}</code>\n"
        )

        def _sol(usd_value) -> str:
            return fmt_sol_value(usd_value, sol_px or 0)

        # ── Launchpad / venue ───────────────────────────────────────
        if sec.launchpad:
            launchpad_line = (
                f"🚀 <b>Launchpad:</b> {sec.launchpad}"
                + (f"  ·  <i>{sec.launchpad_status}</i>" if sec.launchpad_status else "")
                + "\n"
            )
        else:
            launchpad_line = "🚀 <b>Launchpad:</b> N/A (organic listing)\n"
        venue = f"🏛 <b>Pair:</b> {pair_label} on {token.dex_label}\n"
        age = f"🕒 <b>Age:</b> {fmt_age(token.pair_created_at)}\n"

        # ── Market (SOL-denominated) ─────────────────────────────────
        market = (
            "\n<b>━ Market ━</b>\n"
            f"💵 Price: <b>{_sol(token.price_usd)}</b>\n"
            f"📊 MCap:  <b>{_sol(token.market_cap_usd)}</b>"
            + (f"   ·   FDV: {_sol(token.fdv_usd)}" if token.fdv_usd and token.fdv_usd != token.market_cap_usd else "")
            + "\n"
            f"💧 Liquidity: <b>{_sol(token.liquidity_usd)}</b>\n"
        )

        # ── All-time high ───────────────────────────────────────────
        ath_block = ""
        if token.ath_price_usd and token.ath_price_usd > 0:
            ath_pct = ""
            try:
                if token.price_usd and token.price_usd > 0:
                    delta = (float(token.price_usd) - float(token.ath_price_usd)) / float(token.ath_price_usd) * 100
                    ath_pct = f"   ·   from ATH: {_pct(delta)}"
            except Exception:
                pass
            ath_when = ""
            if token.ath_timestamp:
                from datetime import datetime, timezone
                ath_when = f"   ·   <i>{datetime.fromtimestamp(token.ath_timestamp, tz=timezone.utc):%Y-%m-%d}</i>"
            ath_block = (
                "\n<b>━ All-Time High ━</b>\n"
                f"🏔 ATH: <b>{_sol(token.ath_price_usd)}</b>{ath_pct}{ath_when}\n"
            )

        # ── Volume + momentum (SOL) ──────────────────────────────────
        flow = (
            "\n<b>━ Volume (SOL) ━</b>\n"
            f"5m {_sol(token.volume_5m)}  ·  1h {_sol(token.volume_1h)}\n"
            f"6h {_sol(token.volume_6h)}  ·  24h <b>{_sol(token.volume_24h)}</b>\n"
            "\n<b>━ Price Change ━</b>\n"
            f"5m {_pct(token.change_5m)}  ·  1h {_pct(token.change_1h)}\n"
            f"6h {_pct(token.change_6h)}  ·  24h {_pct(token.change_24h)}\n"
        )

        # ── Transactions ────────────────────────────────────────────
        total_1h = token.buys_1h + token.sells_1h
        ratio_1h = (
            f" ({token.buys_1h * 100 // total_1h}% buys)" if total_1h else ""
        )
        txns = (
            "\n<b>━ Transactions (1h) ━</b>\n"
            f"🟢 Buys: <b>{token.buys_1h:,}</b>   🔴 Sells: <b>{token.sells_1h:,}</b>{ratio_1h}\n"
        )

        # ── Risk ────────────────────────────────────────────────────
        risk = f"\n🛡 <b>Risk Score:</b> {fmt_rug_score(sec.rug_score)}\n"

        # ── Socials ─────────────────────────────────────────────────
        social_parts = []
        if soc.website:
            social_parts.append(f'<a href="{soc.website}">🌐 Website</a>')
        if soc.twitter:
            social_parts.append(f'<a href="{soc.twitter}">🐦 Twitter</a>')
        if soc.telegram:
            social_parts.append(f'<a href="{soc.telegram}">✈️ Telegram</a>')
        if soc.discord:
            social_parts.append(f'<a href="{soc.discord}">💬 Discord</a>')
        socials_line = "  ·  ".join(social_parts) if social_parts else "<i>None linked</i>"

        socials = f"\n🔗 <b>Socials:</b> {socials_line}\n"
        chart = f'\n📈 <a href="{token.chart_url}">View chart on Dexscreener</a>'

        return header + launchpad_line + venue + age + market + ath_block + flow + txns + risk + socials + chart
