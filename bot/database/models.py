"""
Warp Bot — Database Models
Full ORM model definitions for all entities.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class User(TimestampMixin, Base):
    """Core user record — one per Telegram user."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # Telegram user ID
    username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    language_code: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Onboarding state
    onboarding_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    key_saved_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Referral system
    referred_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    # Relationships
    wallets: Mapped[List["Wallet"]] = relationship(
        "Wallet", back_populates="user", cascade="all, delete-orphan"
    )
    trading_settings: Mapped[Optional["TradingSettings"]] = relationship(
        "TradingSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    sniper_settings: Mapped[Optional["SniperSettings"]] = relationship(
        "SniperSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    copytrade_settings: Mapped[Optional["CopyTradeSettings"]] = relationship(
        "CopyTradeSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    notification_settings: Mapped[Optional["NotificationSettings"]] = relationship(
        "NotificationSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    referrals: Mapped[List["Referral"]] = relationship(
        "Referral", foreign_keys="Referral.referrer_id", back_populates="referrer"
    )
    rewards: Mapped[List["Reward"]] = relationship(
        "Reward", back_populates="user", cascade="all, delete-orphan"
    )
    token_scans: Mapped[List["TokenScan"]] = relationship(
        "TokenScan", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username}>"


class Wallet(TimestampMixin, Base):
    """Solana wallet belonging to a user. Private key stored encrypted."""

    __tablename__ = "wallets"
    __table_args__ = (UniqueConstraint("user_id", "is_primary", name="uq_user_primary_wallet"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    public_key: Mapped[str] = mapped_column(String(44), nullable=False, unique=True, index=True)
    # AES-256-GCM encrypted private key (base64-encoded ciphertext + nonce)
    encrypted_private_key: Mapped[str] = mapped_column(Text, nullable=False)

    label: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Cached balance (updated periodically — source of truth is on-chain)
    sol_balance: Mapped[Decimal] = mapped_column(
        Numeric(precision=20, scale=9), default=Decimal("0"), nullable=False
    )
    balance_updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="wallets")

    def __repr__(self) -> str:
        return f"<Wallet public_key={self.public_key[:8]}… user_id={self.user_id}>"


class TradingSettings(TimestampMixin, Base):
    """Per-user trading configuration."""

    __tablename__ = "trading_settings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    buy_amount_sol: Mapped[Decimal] = mapped_column(
        Numeric(18, 9), default=Decimal("0.5"), nullable=False
    )
    slippage_bps: Mapped[int] = mapped_column(Integer, default=500, nullable=False)
    priority_fee_lamports: Mapped[int] = mapped_column(Integer, default=100_000, nullable=False)
    mev_protection: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Gas presets stored as JSON: {"turbo": 500000, "fast": 200000, "standard": 100000}
    gas_presets: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="trading_settings")


class SniperSettings(TimestampMixin, Base):
    """Per-user sniper configuration."""

    __tablename__ = "sniper_settings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    sniper_amount_sol: Mapped[Decimal] = mapped_column(
        Numeric(18, 9), default=Decimal("0.1"), nullable=False
    )
    min_liquidity_sol: Mapped[Decimal] = mapped_column(
        Numeric(18, 9), default=Decimal("5.0"), nullable=False
    )
    anti_rug_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    max_buy_tax_pct: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    dev_wallet_filter: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Watched dev wallets
    watched_wallets: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="sniper_settings")


class CopyTradeSettings(TimestampMixin, Base):
    """Per-user copy trade configuration."""

    __tablename__ = "copytrade_settings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    target_wallets: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    copy_size_sol: Mapped[Decimal] = mapped_column(
        Numeric(18, 9), default=Decimal("0.1"), nullable=False
    )
    max_position_sol: Mapped[Decimal] = mapped_column(
        Numeric(18, 9), default=Decimal("1.0"), nullable=False
    )
    auto_sell: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sell_rules: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    blacklist: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="copytrade_settings")


class NotificationSettings(TimestampMixin, Base):
    """Per-user notification preferences."""

    __tablename__ = "notification_settings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    whale_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    dev_sell_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    migration_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sniper_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    execution_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="notification_settings")


class Referral(TimestampMixin, Base):
    """Tracks referral relationships between users."""

    __tablename__ = "referrals"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    referrer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    referred_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    total_fees_generated_sol: Mapped[Decimal] = mapped_column(
        Numeric(18, 9), default=Decimal("0"), nullable=False
    )
    total_rewards_earned_sol: Mapped[Decimal] = mapped_column(
        Numeric(18, 9), default=Decimal("0"), nullable=False
    )

    referrer: Mapped["User"] = relationship("User", foreign_keys=[referrer_id], back_populates="referrals")


class Reward(TimestampMixin, Base):
    """Reward ledger entries per user."""

    __tablename__ = "rewards"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    reward_type: Mapped[str] = mapped_column(String(32), nullable=False)  # trading|referral|loyalty|campaign
    amount_sol: Mapped[Decimal] = mapped_column(Numeric(18, 9), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    claimed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="rewards")


class TokenScan(TimestampMixin, Base):
    """Historical record of token scans performed by users."""

    __tablename__ = "token_scans"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contract_address: Mapped[str] = mapped_column(String(44), nullable=False, index=True)
    token_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    token_symbol: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    # Full snapshot of scan data at time of scan
    scan_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="token_scans")
