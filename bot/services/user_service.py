"""
Warp Bot — User Service
Orchestrates user creation, wallet generation, and onboarding.
All business logic lives here — handlers stay thin.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Optional

from aiogram.types import User as TelegramUser

from bot.config.logging_config import get_logger
from bot.database.engine import get_db_session
from bot.database.repository import (
    UserRepository,
    WalletRepository,
    SettingsRepository,
    ReferralRepository,
    RewardRepository,
)
from bot.database.models import User, Wallet
from bot.wallet.generator import WalletGenerator, GeneratedWallet

logger = get_logger(__name__)


class UserService:

    @staticmethod
    async def get_or_create_user(tg_user: TelegramUser) -> tuple[User, bool]:
        """
        Upsert a user from a Telegram user object.
        Returns (user, is_new).
        """
        async with get_db_session() as session:
            repo = UserRepository(session)
            user, is_new = await repo.get_or_create(
                user_id=tg_user.id,
                username=tg_user.username,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name,
                language_code=tg_user.language_code,
            )
            if is_new:
                # Provision default settings rows
                settings_repo = SettingsRepository(session)
                await settings_repo.get_or_create_trading(tg_user.id)
                await settings_repo.get_or_create_sniper(tg_user.id)
                await settings_repo.get_or_create_copytrade(tg_user.id)
                await settings_repo.get_or_create_notifications(tg_user.id)
            return user, is_new

    @staticmethod
    async def provision_wallet(user_id: int) -> tuple[GeneratedWallet, Wallet]:
        """
        Generate a new Solana wallet for a user if they don't already have one.
        Returns (generated_wallet_with_raw_key, db_wallet).
        The raw private key is returned here for one-time display and is NOT stored.
        """
        async with get_db_session() as session:
            wallet_repo = WalletRepository(session)

            # Idempotent: if primary wallet already exists, return existing (no new key displayed)
            existing = await wallet_repo.get_primary(user_id)
            if existing:
                logger.info("wallet_already_exists", user_id=user_id)
                # Return a placeholder — raw key is not recoverable after initial creation
                placeholder = GeneratedWallet(
                    public_key=existing.public_key,
                    private_key_b58="[HIDDEN — export via Settings > Security]",
                    encrypted_private_key=existing.encrypted_private_key,
                )
                return placeholder, existing

            generated = WalletGenerator.generate()
            wallet = await wallet_repo.create(
                user_id=user_id,
                public_key=generated.public_key,
                encrypted_private_key=generated.encrypted_private_key,
                is_primary=True,
            )
            return generated, wallet

    @staticmethod
    async def get_primary_wallet(user_id: int) -> Optional[Wallet]:
        async with get_db_session() as session:
            repo = WalletRepository(session)
            return await repo.get_primary(user_id)

    @staticmethod
    async def get_sol_balance(user_id: int) -> Decimal:
        """
        Returns cached DB balance. For live balance, use refresh_balance().
        Fast path for UI rendering.
        """
        async with get_db_session() as session:
            repo = WalletRepository(session)
            wallet = await repo.get_primary(user_id)
            if not wallet:
                return Decimal("0")
            return wallet.sol_balance

    @staticmethod
    async def refresh_balance(user_id: int) -> Decimal:
        """
        Fetch live SOL balance from RPC, update cache, return value.
        """
        async with get_db_session() as session:
            wallet_repo = WalletRepository(session)
            wallet = await wallet_repo.get_primary(user_id)
            if not wallet:
                return Decimal("0")

            live_balance = await WalletGenerator.get_sol_balance(wallet.public_key)
            await wallet_repo.update_balance(wallet.id, live_balance)
            logger.info(
                "balance_refreshed",
                user_id=user_id,
                balance=str(live_balance),
            )
            return live_balance

    @staticmethod
    async def confirm_key_saved(user_id: int) -> None:
        async with get_db_session() as session:
            repo = UserRepository(session)
            await repo.mark_key_saved(user_id)

    @staticmethod
    async def complete_onboarding(user_id: int) -> None:
        async with get_db_session() as session:
            repo = UserRepository(session)
            await repo.mark_onboarding_complete(user_id)

    @staticmethod
    async def export_private_key(user_id: int) -> Optional[str]:
        """
        Decrypt and return the private key for security export.
        Logs access event. Never called without explicit user confirmation.
        """
        async with get_db_session() as session:
            repo = WalletRepository(session)
            wallet = await repo.get_primary(user_id)
            if not wallet:
                return None

        from bot.wallet.generator import WalletGenerator
        raw_key = WalletGenerator.decrypt_private_key(wallet.encrypted_private_key)
        logger.warning("private_key_exported", user_id=user_id)
        return raw_key

    @staticmethod
    async def reset_wallet(user_id: int) -> GeneratedWallet:
        """
        Deactivate the user's existing wallet(s) and generate a brand-new one.
        DESTRUCTIVE: any funds left in the old wallet are unrecoverable through
        the bot unless the user previously exported their private key.
        Returns the newly generated wallet (with raw private key for one-time display).
        """
        async with get_db_session() as session:
            wallet_repo = WalletRepository(session)
            removed = await wallet_repo.deactivate_all(user_id)
            generated = WalletGenerator.generate()
            await wallet_repo.create(
                user_id=user_id,
                public_key=generated.public_key,
                encrypted_private_key=generated.encrypted_private_key,
                is_primary=True,
            )
            logger.warning(
                "wallet_reset",
                user_id=user_id,
                removed=removed,
                new_pubkey=generated.public_key[:8],
            )
            return generated

    @staticmethod
    async def get_referral_stats(user_id: int) -> dict:
        async with get_db_session() as session:
            ref_repo = ReferralRepository(session)
            rew_repo = RewardRepository(session)
            count = await ref_repo.get_referral_count(user_id)
            total_rewards = await ref_repo.get_total_rewards(user_id)
            pending_rewards = await rew_repo.get_total_balance(user_id)
            return {
                "referral_count": count,
                "total_rewards_sol": total_rewards,
                "pending_rewards_sol": pending_rewards,
            }
