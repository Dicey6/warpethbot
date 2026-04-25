"""
Warp Bot — Dexscreener API Client
Fetches and structures token intelligence from Dexscreener.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional, List
import re

import aiohttp

from bot.config import settings
from bot.config.logging_config import get_logger

logger = get_logger(__name__)

SOLANA_ADDRESS_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


@dataclass
class SocialLinks:
    website: Optional[str] = None
    twitter: Optional[str] = None
    telegram: Optional[str] = None
    discord: Optional[str] = None


@dataclass
class SecurityInfo:
    mint_authority: Optional[str] = None        # null = renounced ✓
    freeze_authority: Optional[str] = None      # null = renounced ✓
    lp_burned: Optional[bool] = None
    lp_locked: Optional[bool] = None
    top_10_holders_pct: Optional[float] = None
    is_pump_fun: bool = False
    pump_fun_migrated: bool = False
    rug_score: int = 0                          # 0-100, higher = more risk
    launchpad: str = ""                         # e.g. "Pump.fun", "Moonshot"
    launchpad_status: str = ""                  # "bonding curve" | "migrated" | ""


@dataclass
class TokenData:
    # Identity
    contract_address: str
    name: str
    symbol: str
    chain: str = "solana"

    # Market
    price_usd: Decimal = Decimal("0")
    price_sol: Decimal = Decimal("0")
    market_cap_usd: Decimal = Decimal("0")
    fdv_usd: Decimal = Decimal("0")
    liquidity_usd: Decimal = Decimal("0")

    # Volume
    volume_5m: Decimal = Decimal("0")
    volume_1h: Decimal = Decimal("0")
    volume_6h: Decimal = Decimal("0")
    volume_24h: Decimal = Decimal("0")

    # Price change %
    change_5m: float = 0.0
    change_1h: float = 0.0
    change_6h: float = 0.0
    change_24h: float = 0.0

    # Transactions
    buys_5m: int = 0
    sells_5m: int = 0
    buys_1h: int = 0
    sells_1h: int = 0

    # All-time high (best-effort, sourced from GeckoTerminal daily OHLCV)
    ath_price_usd: Optional[Decimal] = None
    ath_timestamp: Optional[int] = None  # unix seconds

    # SOL/USD reference price captured at scan time (for SOL-denominated display)
    sol_price_usd: Optional[Decimal] = None

    # Pool info
    dex_id: str = ""
    dex_label: str = ""                        # human-friendly DEX name
    quote_symbol: str = ""                     # e.g. "SOL", "USDC"
    pair_address: str = ""
    pair_created_at: Optional[int] = None      # unix timestamp

    # Links
    dex_url: str = ""
    chart_url: str = ""

    # Social & security
    socials: SocialLinks = field(default_factory=SocialLinks)
    security: SecurityInfo = field(default_factory=SecurityInfo)

    # Raw response snapshot
    raw: dict = field(default_factory=dict)


class DexscreenerClient:
    """
    Async HTTP client for the Dexscreener API.
    Includes retry logic, error handling, and structured data parsing.
    """

    BASE_URL = "https://api.dexscreener.com/latest/dex"
    TIMEOUT = aiohttp.ClientTimeout(total=15)
    SOL_MINT = "So11111111111111111111111111111111111111112"
    _SOL_PRICE_TTL_SECONDS = 60

    def __init__(self):
        self._session: Optional[aiohttp.ClientSession] = None
        self._sol_price: Optional[Decimal] = None
        self._sol_price_ts: float = 0.0

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=self.TIMEOUT,
                headers={"User-Agent": "WarpBot/1.0"},
            )
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def get_sol_price_usd(self) -> Optional[Decimal]:
        """Cached SOL/USD price from Dexscreener (TTL ~60s). Returns None on failure."""
        import time
        now = time.time()
        if self._sol_price is not None and (now - self._sol_price_ts) < self._SOL_PRICE_TTL_SECONDS:
            return self._sol_price
        url = f"{self.BASE_URL}/tokens/{self.SOL_MINT}"
        try:
            session = await self._get_session()
            async with session.get(url) as resp:
                if resp.status != 200:
                    return self._sol_price
                data = await resp.json()
        except Exception as exc:
            logger.warning("sol_price_fetch_failed", error=str(exc))
            return self._sol_price

        pairs = [p for p in (data.get("pairs") or []) if p.get("chainId") == "solana"]
        usdc_pairs = [p for p in pairs if (p.get("quoteToken") or {}).get("symbol") in ("USDC", "USDT")]
        candidates = usdc_pairs or pairs
        if not candidates:
            return self._sol_price
        best = max(candidates, key=lambda p: float(p.get("liquidity", {}).get("usd", 0) or 0))
        try:
            price = Decimal(str(best.get("priceUsd") or 0))
        except Exception:
            return self._sol_price
        if price > 0:
            self._sol_price = price
            self._sol_price_ts = now
        return self._sol_price

    async def _fetch_ath(self, pair_address: str) -> tuple[Optional[Decimal], Optional[int]]:
        """
        Best-effort ATH lookup via GeckoTerminal's free public OHLCV endpoint.
        Returns (ath_price_usd, ath_unix_ts) or (None, None) on any failure.
        """
        if not pair_address:
            return None, None
        url = (
            "https://api.geckoterminal.com/api/v2/networks/solana/"
            f"pools/{pair_address}/ohlcv/day?aggregate=1&limit=1000&currency=usd"
        )
        try:
            session = await self._get_session()
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                if resp.status != 200:
                    return None, None
                data = await resp.json()
        except Exception as exc:
            logger.warning("ath_fetch_failed", error=str(exc))
            return None, None

        candles = (
            data.get("data", {}).get("attributes", {}).get("ohlcv_list") or []
        )
        if not candles:
            return None, None

        # ohlcv_list rows: [ts, open, high, low, close, volume]
        best_ts, best_high = 0, 0.0
        for row in candles:
            try:
                ts = int(row[0])
                high = float(row[2] or 0)
                if high > best_high:
                    best_high = high
                    best_ts = ts
            except (IndexError, TypeError, ValueError):
                continue
        if best_high <= 0:
            return None, None
        return Decimal(str(best_high)), best_ts

    async def fetch_token(self, contract_address: str) -> Optional[TokenData]:
        """
        Fetch token data by contract address.
        Returns the most liquid pair for this token on Solana.
        """
        if not SOLANA_ADDRESS_RE.match(contract_address):
            logger.warning("invalid_contract_address", address=contract_address)
            return None

        url = f"{self.BASE_URL}/tokens/{contract_address}"
        try:
            session = await self._get_session()
            async with session.get(url) as resp:
                if resp.status == 429:
                    logger.warning("dexscreener_rate_limited")
                    return None
                if resp.status != 200:
                    logger.warning("dexscreener_error", status=resp.status)
                    return None
                data = await resp.json()
        except aiohttp.ClientError as exc:
            logger.error("dexscreener_request_failed", error=str(exc))
            return None

        pairs = data.get("pairs") or []
        if not pairs:
            return None

        # Filter to Solana pairs and pick highest liquidity
        sol_pairs = [p for p in pairs if p.get("chainId") == "solana"]
        if not sol_pairs:
            sol_pairs = pairs  # fallback to any chain

        pair = max(sol_pairs, key=lambda p: float(p.get("liquidity", {}).get("usd", 0) or 0))
        token = self._parse_pair(contract_address, pair)

        # Enrich with ATH (non-fatal if it fails)
        ath_price, ath_ts = await self._fetch_ath(token.pair_address)
        if ath_price is not None:
            # Never let ATH be lower than the current price (handles fresh pools)
            if token.price_usd and ath_price < token.price_usd:
                ath_price = token.price_usd
            token.ath_price_usd = ath_price
            token.ath_timestamp = ath_ts

        # Reference SOL price for SOL-denominated display
        token.sol_price_usd = await self.get_sol_price_usd()
        return token

    def _parse_pair(self, contract_address: str, pair: dict) -> TokenData:
        base = pair.get("baseToken", {})
        info = pair.get("info", {})
        socials_raw = info.get("socials", [])
        price_change = pair.get("priceChange", {})
        txns = pair.get("txns", {})
        volume = pair.get("volume", {})

        # Parse socials
        socials = SocialLinks()
        for s in socials_raw:
            s_type = s.get("type", "").lower()
            url = s.get("url", "")
            if s_type == "twitter":
                socials.twitter = url
            elif s_type == "telegram":
                socials.telegram = url
            elif s_type == "discord":
                socials.discord = url
            elif s_type == "website":
                socials.website = url

        # Check website in websites array too
        for w in info.get("websites", []):
            if w.get("url") and not socials.website:
                socials.website = w.get("url")

        # ── DEX + launchpad detection ────────────────────────────────
        dex_id_raw = (pair.get("dexId") or "").lower()
        labels = [str(l).lower() for l in (pair.get("labels") or [])]
        url_lower = (pair.get("url") or "").lower()

        DEX_LABELS = {
            "pumpfun": "Pump.fun",
            "pumpswap": "PumpSwap",
            "raydium": "Raydium",
            "raydium-clmm": "Raydium CLMM",
            "meteora": "Meteora",
            "meteora-dlmm": "Meteora DLMM",
            "orca": "Orca",
            "orca-whirlpool": "Orca Whirlpools",
            "moonshot": "Moonshot",
            "fluxbeam": "FluxBeam",
            "phoenix": "Phoenix",
            "lifinity": "Lifinity",
            "openbook": "OpenBook",
        }
        dex_label = DEX_LABELS.get(dex_id_raw, dex_id_raw.title() or "Unknown")

        security = SecurityInfo()
        # Launchpad inference
        if dex_id_raw == "pumpfun" or "pumpfun" in url_lower:
            security.launchpad = "Pump.fun"
            security.launchpad_status = "bonding curve"
            security.is_pump_fun = True
        elif dex_id_raw == "pumpswap" or "pumpswap" in url_lower:
            security.launchpad = "Pump.fun"
            security.launchpad_status = "migrated → PumpSwap"
            security.is_pump_fun = True
            security.pump_fun_migrated = True
        elif dex_id_raw == "moonshot" or "moonshot" in labels:
            security.launchpad = "Moonshot"
            security.launchpad_status = "bonding curve"
        elif "pumpfun" in labels or any("pump" in l for l in labels):
            security.launchpad = "Pump.fun"
            security.launchpad_status = "migrated"
            security.is_pump_fun = True
            security.pump_fun_migrated = True

        # Rug score — simplified heuristic
        rug_score = 0
        liq_usd = float(pair.get("liquidity", {}).get("usd", 0) or 0)
        if liq_usd < 5_000:
            rug_score += 40
        elif liq_usd < 20_000:
            rug_score += 20
        mcap = float((pair.get("marketCap") or pair.get("fdv") or 0))
        if mcap > 0 and liq_usd > 0:
            if liq_usd / mcap < 0.01:
                rug_score += 25
        if not socials.twitter and not socials.website:
            rug_score += 15
        security.rug_score = min(rug_score, 100)

        pair_url = pair.get("url", "")
        chart_url = pair_url if pair_url else f"https://dexscreener.com/solana/{contract_address}"

        return TokenData(
            contract_address=contract_address,
            name=base.get("name", "Unknown"),
            symbol=base.get("symbol", "???"),
            chain="solana",
            price_usd=Decimal(str(pair.get("priceUsd") or 0)),
            market_cap_usd=Decimal(str(pair.get("marketCap") or pair.get("fdv") or 0)),
            fdv_usd=Decimal(str(pair.get("fdv") or 0)),
            liquidity_usd=Decimal(str(pair.get("liquidity", {}).get("usd") or 0)),
            volume_5m=Decimal(str(volume.get("m5") or 0)),
            volume_1h=Decimal(str(volume.get("h1") or 0)),
            volume_6h=Decimal(str(volume.get("h6") or 0)),
            volume_24h=Decimal(str(volume.get("h24") or 0)),
            change_5m=float(price_change.get("m5") or 0),
            change_1h=float(price_change.get("h1") or 0),
            change_6h=float(price_change.get("h6") or 0),
            change_24h=float(price_change.get("h24") or 0),
            buys_5m=int(txns.get("m5", {}).get("buys") or 0),
            sells_5m=int(txns.get("m5", {}).get("sells") or 0),
            buys_1h=int(txns.get("h1", {}).get("buys") or 0),
            sells_1h=int(txns.get("h1", {}).get("sells") or 0),
            dex_id=pair.get("dexId", ""),
            dex_label=dex_label,
            quote_symbol=(pair.get("quoteToken") or {}).get("symbol", ""),
            pair_address=pair.get("pairAddress", ""),
            pair_created_at=pair.get("pairCreatedAt"),
            dex_url=pair_url,
            chart_url=chart_url,
            socials=socials,
            security=security,
            raw=pair,
        )


# Module-level singleton
dexscreener_client = DexscreenerClient()
