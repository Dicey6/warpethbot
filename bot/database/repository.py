"""
Warp Bot — Repository Layer
All database read/write operations isolated here.
Handlers never touch SQLAlchemy directly.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from bot.config.logging_config import get_logger
from .models import (
    CopyTradeSettings,
    NotificationSettings,
    Referral,
    Reward,
    SniperSettings,
    TokenScan,
    TradingSettings,
    User,
    Wallet,
)

logger = get_logger(__name__)


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: int, eager: bool = False) -> Optional[User]:
        stmt = select(User).where(User.id == user_id)
        if eager:
            stmt = stmt.options(
                selectinload(User.wallets),
                selectinload(User.trading_settings),
                selectinload(User.sniper_settings),
                selectinload(User.copytrade_settings),
                selectinload(User.notification_settings),
            )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(
        self,
        user_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        language_code: Optional[str] = None,
    ) -> tuple[User, bool]:
        user = await self.get_by_id(user_id)
        if user:
            # Update mutable fields
            user.username = username
            user.first_name = first_name
            user.last_name = last_name
            return user, False

        user = User(
            id=user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            language_code=language_code,
        )
        self.session.add(user)
        await self.session.flush()
        logger.info("user_created", user_id=user_id, username=username)
        return user, True

    async def mark_key_saved(self, user_id: int) -> None:
        user = await self.get_by_id(user_id)
        if user:
            user.key_saved_confirmed = True

    async def mark_onboarding_complete(self, user_id: int) -> None:
        user = await self.get_by_id(user_id)
        if user:
            user.onboarding_complete = True

    async def set_referred_by(self, user_id: int, referrer_id: int) -> None:
        user = await self.get_by_id(user_id)
        if user and not user.referred_by:
            user.referred_by = referrer_id


class WalletRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_primary(self, user_id: int) -> Optional[Wallet]:
        stmt = select(Wallet).where(
            Wallet.user_id == user_id,
            Wallet.is_primary == True,
            Wallet.is_active == True,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        user_id: int,
        public_key: str,
        encrypted_private_key: str,
        is_primary: bool = True,
    ) -> Wallet:
        wallet = Wallet(
            user_id=user_id,
            public_key=public_key,
            encrypted_private_key=encrypted_private_key,
            is_primary=is_primary,
        )
        self.session.add(wallet)
        await self.session.flush()
        logger.info("wallet_created", user_id=user_id, public_key=public_key[:8])
        return wallet

    async def update_balance(self, wallet_id, sol_balance: Decimal) -> None:
        from datetime import datetime, timezone
        wallet = await self.session.get(Wallet, wallet_id)
        if wallet:
            wallet.sol_balance = sol_balance
            wallet.balance_updated_at = datetime.now(timezone.utc)

    async def deactivate_all(self, user_id: int) -> int:
        """
        Soft-delete every wallet for a user (sets is_active=False, is_primary=False).
        Returns the number of wallets touched. Encrypted keys remain in the DB
        for audit, but the wallet is no longer surfaced to the user.
        """
        stmt = select(Wallet).where(Wallet.user_id == user_id, Wallet.is_active == True)
        result = await self.session.execute(stmt)
        wallets = result.scalars().all()
        for w in wallets:
            w.is_active = False
            w.is_primary = False
        await self.session.flush()
        return len(wallets)


class SettingsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_trading(self, user_id: int) -> TradingSettings:
        stmt = select(TradingSettings).where(TradingSettings.user_id == user_id)
        result = await self.session.execute(stmt)
        settings = result.scalar_one_or_none()
        if not settings:
            settings = TradingSettings(user_id=user_id)
            self.session.add(settings)
            await self.session.flush()
        return settings

    async def get_or_create_sniper(self, user_id: int) -> SniperSettings:
        stmt = select(SniperSettings).where(SniperSettings.user_id == user_id)
        result = await self.session.execute(stmt)
        settings = result.scalar_one_or_none()
        if not settings:
            settings = SniperSettings(user_id=user_id)
            self.session.add(settings)
            await self.session.flush()
        return settings

    async def get_or_create_copytrade(self, user_id: int) -> CopyTradeSettings:
        stmt = select(CopyTradeSettings).where(CopyTradeSettings.user_id == user_id)
        result = await self.session.execute(stmt)
        settings = result.scalar_one_or_none()
        if not settings:
            settings = CopyTradeSettings(user_id=user_id)
            self.session.add(settings)
            await self.session.flush()
        return settings

    async def get_or_create_notifications(self, user_id: int) -> NotificationSettings:
        stmt = select(NotificationSettings).where(NotificationSettings.user_id == user_id)
        result = await self.session.execute(stmt)
        settings = result.scalar_one_or_none()
        if not settings:
            settings = NotificationSettings(user_id=user_id)
            self.session.add(settings)
            await self.session.flush()
        return settings


class ReferralRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_referral_count(self, user_id: int) -> int:
        stmt = select(Referral).where(Referral.referrer_id == user_id)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())

    async def create_referral(self, referrer_id: int, referred_id: int) -> Referral:
        referral = Referral(referrer_id=referrer_id, referred_id=referred_id)
        self.session.add(referral)
        await self.session.flush()
        return referral

    async def get_total_rewards(self, user_id: int) -> Decimal:
        stmt = select(Referral).where(Referral.referrer_id == user_id)
        result = await self.session.execute(stmt)
        referrals = result.scalars().all()
        return sum(r.total_rewards_earned_sol for r in referrals)


class RewardRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_total_balance(self, user_id: int) -> Decimal:
        stmt = select(Reward).where(Reward.user_id == user_id, Reward.claimed == False)
        result = await self.session.execute(stmt)
        rewards = result.scalars().all()
        return sum(r.amount_sol for r in rewards)


class TokenScanRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_scan(
        self,
        user_id: int,
        contract_address: str,
        token_name: Optional[str],
        token_symbol: Optional[str],
        scan_data: dict,
    ) -> TokenScan:
        scan = TokenScan(
            user_id=user_id,
            contract_address=contract_address,
            token_name=token_name,
            token_symbol=token_symbol,
            scan_data=scan_data,
        )
        self.session.add(scan)
        await self.session.flush()
        return scan

    async def get_recent_scans(self, user_id: int, limit: int = 10) -> list[TokenScan]:
        stmt = (
            select(TokenScan)
            .where(TokenScan.user_id == user_id)
            .order_by(TokenScan.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
