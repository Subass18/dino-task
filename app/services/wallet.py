from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import IdempotencyKey, OwnerType, TransactionType
from app.repositories import LedgerRepository


@dataclass
class OperationResult:
    success: bool
    transaction_id: int | None
    balance_after: Decimal | None
    account_id: int | None
    error_code: str | None


class WalletService:
    def __init__(self, db: Session):
        self._db = db
        self._ledger = LedgerRepository(db)

    def topup(
        self, idempotency_key: str, user_id: str, asset_code: str, amount: Decimal
    ) -> OperationResult:
        return self._credit_user(
            idempotency_key, user_id, asset_code, amount, TransactionType.topup
        )

    def bonus(
        self, idempotency_key: str, user_id: str, asset_code: str, amount: Decimal
    ) -> OperationResult:
        return self._credit_user(
            idempotency_key, user_id, asset_code, amount, TransactionType.bonus
        )

    def spend(
        self, idempotency_key: str, user_id: str, asset_code: str, amount: Decimal
    ) -> OperationResult:
        existing, reserved = self._reserve_idempotency_key(idempotency_key)
        if not reserved and existing and existing.response_status is not None:
            return OperationResult(
                success=True,
                transaction_id=None,
                balance_after=Decimal(existing.response_body) if existing.response_body else None,
                account_id=None,
                error_code=None,
            )
        if not reserved:
            return OperationResult(False, None, None, None, "idempotency_key_conflict")

        asset = self._ledger.get_asset_type(asset_code)
        if not asset:
            return OperationResult(False, None, None, None, "unknown asset")

        user_acc = self._ledger.get_account_by_owner_asset(OwnerType.user, user_id, asset.id)
        if not user_acc:
            return OperationResult(False, None, None, None, "account not found")

        current = self._ledger.get_balance(user_acc.id)
        if current < amount:
            return OperationResult(False, None, None, None, "insufficient balance")

        treasury_id = self._ledger.ensure_treasury_account(asset.id)
        txn = self._ledger.execute_double_entry(
            TransactionType.spend, existing.id, user_acc.id, treasury_id, amount
        )
        balance = self._ledger.get_balance(user_acc.id)
        self._store_idempotency_response(existing, 200, str(balance))
        return OperationResult(success=True, transaction_id=txn.id, balance_after=balance, account_id=None, error_code=None)

    def get_balance(self, user_id: str, asset_code: str) -> OperationResult:
        asset = self._ledger.get_asset_type(asset_code)
        if not asset:
            return OperationResult(False, None, None, None, "unknown asset")
        acc = self._ledger.get_or_create_account(OwnerType.user, user_id, asset.id)
        balance = self._ledger.get_balance(acc.id)
        return OperationResult(success=True, transaction_id=None, balance_after=balance, account_id=acc.id, error_code=None)

    def _credit_user(
        self,
        idempotency_key: str,
        user_id: str,
        asset_code: str,
        amount: Decimal,
        txn_type: TransactionType,
    ) -> OperationResult:
        existing, reserved = self._reserve_idempotency_key(idempotency_key)
        if not reserved and existing and existing.response_status is not None:
            return OperationResult(
                success=True,
                transaction_id=None,
                balance_after=Decimal(existing.response_body) if existing.response_body else None,
                account_id=None,
                error_code=None,
            )
        if not reserved:
            return OperationResult(False, None, None, None, "idempotency_key_conflict")

        asset = self._ledger.get_asset_type(asset_code)
        if not asset:
            return OperationResult(False, None, None, None, "unknown asset")

        treasury_id = self._ledger.ensure_treasury_account(asset.id)
        user_acc = self._ledger.get_or_create_account(OwnerType.user, user_id, asset.id)
        txn = self._ledger.execute_double_entry(
            txn_type, existing.id, treasury_id, user_acc.id, amount
        )
        balance = self._ledger.get_balance(user_acc.id)
        self._store_idempotency_response(existing, 200, str(balance))
        return OperationResult(success=True, transaction_id=txn.id, balance_after=balance, account_id=None, error_code=None)

    def _reserve_idempotency_key(self, key: str) -> tuple[IdempotencyKey | None, bool]:
        existing = self._db.execute(
            select(IdempotencyKey).where(IdempotencyKey.key == key)
        ).scalars().first()
        if existing:
            return existing, False
        try:
            ik = IdempotencyKey(key=key)
            self._db.add(ik)
            self._db.flush()
            return ik, True
        except IntegrityError:
            self._db.rollback()
            existing = self._db.execute(
                select(IdempotencyKey).where(IdempotencyKey.key == key)
            ).scalars().first()
            return existing, False

    def _store_idempotency_response(self, key_row: IdempotencyKey, status: int, body: str) -> None:
        key_row.response_status = status
        key_row.response_body = body
        self._db.flush()
