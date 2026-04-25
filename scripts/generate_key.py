#!/usr/bin/env python3
"""
Warp Bot — Encryption Key Generator
Run once to generate ENCRYPTION_KEY for .env
"""
import secrets

key = secrets.token_hex(32)
print("Generated ENCRYPTION_KEY (paste into .env):")
print(f"\nENCRYPTION_KEY={key}\n")
print("⚠️  Store this key securely. Losing it means losing access to all stored private keys.")
