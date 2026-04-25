"""
Warp Bot — Input Validators
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

SOLANA_ADDRESS_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def is_valid_solana_address(address: str) -> bool:
    """Returns True if the string looks like a valid Solana public key."""
    return bool(SOLANA_ADDRESS_RE.match(address.strip()))


def parse_sol_amount(text: str) -> Decimal | None:
    """
    Parse a user-provided SOL amount string.
    Returns None if invalid or out of range.
    """
    text = text.strip().upper().replace("SOL", "").strip()
    try:
        amount = Decimal(text)
        if amount <= 0 or amount > 10_000:
            return None
        return amount
    except InvalidOperation:
        return None


def parse_slippage(text: str) -> int | None:
    """
    Parse slippage input (0.1 to 99.9 percent).
    Returns basis points or None if invalid.
    """
    text = text.strip().replace("%", "")
    try:
        pct = float(text)
        if pct < 0.1 or pct > 99.9:
            return None
        return int(pct * 100)
    except ValueError:
        return None
