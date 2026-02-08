from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Enum, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.models.base import Base
from app.models.enums import OwnerType, TransactionType


class AssetType(Base):
    __tablename__ = "asset_types"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    name = Column(String(128), nullable=False)


class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True, index=True)
    owner_type = Column(Enum(OwnerType), nullable=False, index=True)
    owner_id = Column(String(64), nullable=False, index=True)
    asset_type_id = Column(Integer, ForeignKey("asset_types.id"), nullable=False, index=True)
    __table_args__ = (
        UniqueConstraint("owner_type", "owner_id", "asset_type_id", name="uq_account_owner_asset"),
    )
    asset_type = relationship("AssetType")
    entries = relationship("LedgerEntry", back_populates="account", order_by="LedgerEntry.id")


class LedgerTransaction(Base):
    __tablename__ = "ledger_transactions"
    id = Column(Integer, primary_key=True, index=True)
    type = Column(Enum(TransactionType), nullable=False, index=True)
    idempotency_key_id = Column(Integer, ForeignKey("idempotency_keys.id"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    entries = relationship("LedgerEntry", back_populates="transaction", order_by="LedgerEntry.id")


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("ledger_transactions.id"), nullable=False, index=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False, index=True)
    amount = Column(Numeric(20, 4), nullable=False)
    account = relationship("Account", back_populates="entries")
    transaction = relationship("LedgerTransaction", back_populates="entries")


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(128), unique=True, nullable=False, index=True)
    response_status = Column(Integer, nullable=True)
    response_body = Column(String(4096), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
