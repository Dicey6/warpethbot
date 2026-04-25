"""
Warp Bot — Key Cipher
AES-256-GCM encryption for Solana private keys stored in the database.
Each encryption call produces a unique nonce — ciphertexts are never identical.
"""
from __future__ import annotations

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from bot.config import settings
from bot.config.logging_config import get_logger

logger = get_logger(__name__)

_NONCE_SIZE = 12  # 96-bit GCM nonce


class KeyCipher:
    """
    Symmetric encryption wrapper around AES-256-GCM.

    Storage format (base64-encoded):  nonce(12) || ciphertext
    """

    def __init__(self, key: bytes | None = None):
        raw_key = key or settings.encryption_key_bytes
        if len(raw_key) != 32:
            raise ValueError("AES-256 requires a 32-byte key (64 hex chars in .env).")
        self._aes = AESGCM(raw_key)

    def encrypt(self, plaintext: str) -> str:
        """Return base64-encoded nonce+ciphertext."""
        nonce = os.urandom(_NONCE_SIZE)
        ct = self._aes.encrypt(nonce, plaintext.encode(), None)
        return base64.b64encode(nonce + ct).decode()

    def decrypt(self, token: str) -> str:
        """Decrypt base64-encoded nonce+ciphertext, return plaintext."""
        raw = base64.b64decode(token.encode())
        nonce, ct = raw[:_NONCE_SIZE], raw[_NONCE_SIZE:]
        return self._aes.decrypt(nonce, ct, None).decode()


# Module-level singleton — shared across the process
cipher = KeyCipher()
