"""
Warp Bot — Wallet Generator
Generates Ed25519 Solana keypairs and fetches on-chain SOL balance.

Private-key format: full 64-byte secret key (seed || public_key) encoded in
base58. This is the standard Solana export format used by Phantom, Solflare,
Backpack, the Solana CLI, etc., so users can import their Warp wallet anywhere.
"""
from __future__ import annotations

import base58
from dataclasses import dataclass
from decimal import Decimal

import aiohttp

from bot.config import settings
from bot.config.logging_config import get_logger
from .crypto import cipher

logger = get_logger(__name__)


@dataclass
class GeneratedWallet:
    public_key: str
    private_key_b58: str          # 64-byte secret, base58 — shown to user ONCE
    encrypted_private_key: str    # encrypted form for storage


def _seed_to_full_secret(seed_bytes: bytes) -> bytes:
    """Given a 32-byte Ed25519 seed, return the 64-byte (seed || pubkey) secret."""
    try:
        from solders.keypair import Keypair  # type: ignore
        kp = Keypair.from_seed(seed_bytes)
        return bytes(kp)  # 64 bytes
    except ImportError:
        import nacl.signing  # type: ignore
        sk = nacl.signing.SigningKey(seed_bytes)
        return bytes(sk) + bytes(sk.verify_key)  # 32 + 32 = 64


class WalletGenerator:
    """Generates and manages Solana wallets."""

    @staticmethod
    def generate() -> GeneratedWallet:
        """
        Generate a new random Ed25519 Solana keypair.
        Returns the 64-byte secret key (base58) — the format Phantom/Solflare
        and the Solana CLI accept on import.
        """
        try:
            from solders.keypair import Keypair  # type: ignore
            keypair = Keypair()
            public_key = str(keypair.pubkey())
            secret_bytes = bytes(keypair)              # 64 bytes
        except ImportError:
            import nacl.signing  # type: ignore
            signing_key = nacl.signing.SigningKey.generate()
            verify_key = signing_key.verify_key
            secret_bytes = bytes(signing_key) + bytes(verify_key)
            public_key = base58.b58encode(bytes(verify_key)).decode()

        private_key_b58 = base58.b58encode(secret_bytes).decode()
        encrypted_private_key = cipher.encrypt(private_key_b58)
        logger.info("wallet_generated", public_key=public_key[:8])
        return GeneratedWallet(
            public_key=public_key,
            private_key_b58=private_key_b58,
            encrypted_private_key=encrypted_private_key,
        )

    @staticmethod
    def decrypt_private_key(encrypted_private_key: str) -> str:
        """
        Decrypt and return the wallet secret in the standard 64-byte base58 form.
        Legacy wallets that stored just the 32-byte seed are upgraded on the fly
        to the full 64-byte form (the public key is derived from the seed).
        """
        raw = cipher.decrypt(encrypted_private_key)
        try:
            decoded = base58.b58decode(raw)
        except Exception:
            return raw

        if len(decoded) == 64:
            return raw  # already in the modern format
        if len(decoded) == 32:
            full = _seed_to_full_secret(decoded)
            return base58.b58encode(full).decode()
        return raw

    @staticmethod
    async def get_sol_balance(public_key: str) -> Decimal:
        """Fetch current SOL balance from the configured RPC endpoint."""
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getBalance",
            "params": [public_key, {"commitment": "confirmed"}],
        }
        try:
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=10)
            ) as session:
                async with session.post(settings.solana_rpc_url, json=payload) as resp:
                    if resp.status != 200:
                        logger.warning("rpc_bad_status", status=resp.status)
                        return Decimal("0")
                    data = await resp.json()
                    lamports = data.get("result", {}).get("value", 0)
                    return Decimal(str(lamports)) / Decimal("1_000_000_000")
        except Exception as exc:
            logger.error("rpc_balance_error", error=str(exc), public_key=public_key[:8])
            return Decimal("0")
