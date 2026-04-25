"""
Warp Bot — Formatting Utilities
All display formatting functions for numbers, addresses, percentages, etc.
"""
from __future__ import annotations

from decimal import Decimal
from datetime import datetime, timezone
from typing import Union


Number = Union[int, float, Decimal]


def fmt_sol(amount: Number, decimals: int = 4) -> str:
    """Format a SOL amount: 0.0000 SOL"""
    return f"{float(amount):.{decimals}f} SOL"


def fmt_usd(amount: Number) -> str:
    """Format USD with appropriate precision."""
    f = float(amount)
    if f == 0:
        return "$0.00"
    if f < 0.000001:
        return f"${f:.10f}"
    if f < 0.01:
        return f"${f:.6f}"
    if f < 1:
        return f"${f:.4f}"
    if f < 1_000:
        return f"${f:,.2f}"
    if f < 1_000_000:
        return f"${f/1_000:.2f}K"
    if f < 1_000_000_000:
        return f"${f/1_000_000:.2f}M"
    return f"${f/1_000_000_000:.2f}B"


def _trim_zeros(s: str) -> str:
    """Strip trailing zeros and a dangling decimal point: '1.20' -> '1.2', '5.00' -> '5'."""
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s or "0"


def fmt_sol_value(usd_amount: Number, sol_price_usd: Number) -> str:
    """
    Convert a USD value into a SOL-denominated, human-readable string with
    K / M / B suffixes. Falls back to the USD figure when sol_price is missing.
    """
    usd = float(usd_amount or 0)
    sol_px = float(sol_price_usd or 0)
    if sol_px <= 0:
        return fmt_usd(usd) + " (SOL price unavailable)"
    sol = usd / sol_px
    if sol == 0:
        return "0 SOL"
    abs_sol = abs(sol)
    sign = "-" if sol < 0 else ""
    if abs_sol < 0.0001:
        return f"{sol:.8f} SOL"
    if abs_sol < 0.01:
        return f"{sol:.6f} SOL"
    if abs_sol < 1:
        return f"{sol:.4f} SOL"
    if abs_sol < 1_000:
        return f"{_trim_zeros(f'{abs_sol:,.2f}')} SOL" if not sign else f"-{_trim_zeros(f'{abs_sol:,.2f}')} SOL"
    if abs_sol < 1_000_000:
        return f"{sign}{_trim_zeros(f'{abs_sol/1_000:.2f}')}K SOL"
    if abs_sol < 1_000_000_000:
        return f"{sign}{_trim_zeros(f'{abs_sol/1_000_000:.2f}')}M SOL"
    return f"{sign}{_trim_zeros(f'{abs_sol/1_000_000_000:.2f}')}B SOL"


def fmt_large(amount: Number) -> str:
    """Format large numbers with K/M/B suffixes."""
    f = float(amount)
    if f < 1_000:
        return f"{f:.0f}"
    if f < 1_000_000:
        return f"{f/1_000:.1f}K"
    if f < 1_000_000_000:
        return f"{f/1_000_000:.2f}M"
    return f"{f/1_000_000_000:.2f}B"


def fmt_pct(value: float, show_sign: bool = True) -> str:
    """Format percentage with sign."""
    sign = "+" if value > 0 and show_sign else ""
    return f"{sign}{value:.2f}%"


def fmt_change(value: float) -> str:
    """Format price change with emoji arrow."""
    if value > 0:
        return f"🟢 +{value:.2f}%"
    if value < 0:
        return f"🔴 {value:.2f}%"
    return f"⚪ 0.00%"


def fmt_address(address: str, chars: int = 4) -> str:
    """Shorten an address: Abc1...xyz9"""
    if len(address) <= chars * 2:
        return address
    return f"{address[:chars]}...{address[-chars:]}"


def fmt_age(unix_ts: int | None) -> str:
    """Human-readable age from a unix timestamp."""
    if not unix_ts:
        return "Unknown"
    created = datetime.fromtimestamp(unix_ts / 1000, tz=timezone.utc)
    delta = datetime.now(timezone.utc) - created
    seconds = int(delta.total_seconds())
    if seconds < 60:
        return f"{seconds}s ago"
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    return f"{seconds // 86400}d ago"


def fmt_rug_score(score: int) -> str:
    """Visual rug risk indicator."""
    if score <= 20:
        return f"🟢 Low ({score}/100)"
    if score <= 50:
        return f"🟡 Medium ({score}/100)"
    if score <= 75:
        return f"🟠 High ({score}/100)"
    return f"🔴 Critical ({score}/100)"


def esc(text: str) -> str:
    """Escape MarkdownV2 special characters."""
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in str(text))
