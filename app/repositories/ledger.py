from decimal import Decimal

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import Account, AssetType, LedgerTransaction, LedgerEntry, OwnerType, TransactionType


class LedgerRepository:
    def __init__(self, db: Session):
        self._db = db

    def get_or_create_account(
        self, owner_type: OwnerType, owner_id: str, asset_type_id: int
    ) -> Account:
        acc = self._db.execute(
            select(Account).where(
                Account.owner_type == owner_type,
                Account.owner_id == owner_id,
                Account.asset_type_id == asset_type_id,
            )
        ).scalars().first()
        if acc:
            return acc
        acc = Account(owner_type=owner_type, owner_id=owner_id, asset_type_id=asset_type_id)
        self._db.add(acc)
        self._db.flush()
        return acc

    def get_asset_type(self, code: str) -> AssetType | None:
        return self._db.execute(
            select(AssetType).where(AssetType.code == code)
        ).scalars().first()

    def get_account_by_owner_asset(
        self, owner_type: OwnerType, owner_id: str, asset_type_id: int
    ) -> Account | None:
        return self._db.execute(
            select(Account).where(
                Account.owner_type == owner_type,
                Account.owner_id == owner_id,
                Account.asset_type_id == asset_type_id,
            )
        ).scalars().first()

    def get_balance(self, account_id: int) -> Decimal:
        row = self._db.execute(
            select(func.coalesce(func.sum(LedgerEntry.amount), 0)).where(
                LedgerEntry.account_id == account_id
            )
        ).scalar()
        return Decimal(str(row))

    def execute_double_entry(
        self,
        txn_type: TransactionType,
        idempotency_key_id: int | None,
        debit_account_id: int,
        credit_account_id: int,
        amount: Decimal,
    ) -> LedgerTransaction:
        self._lock_accounts([debit_account_id, credit_account_id])
        txn = LedgerTransaction(type=txn_type, idempotency_key_id=idempotency_key_id)
        self._db.add(txn)
        self._db.flush()
        self._db.add(LedgerEntry(transaction_id=txn.id, account_id=debit_account_id, amount=-amount))
        self._db.add(LedgerEntry(transaction_id=txn.id, account_id=credit_account_id, amount=amount))
        self._db.flush()
        return txn

    def ensure_treasury_account(self, asset_type_id: int) -> int:
        acc = self.get_or_create_account(OwnerType.system, "treasury", asset_type_id)
        return acc.id

    def _lock_accounts(self, account_ids: list[int]) -> list[Account]:
        if not account_ids:
            return []
        ordered = sorted(set(account_ids))
        stmt = select(Account).where(Account.id.in_(ordered)).with_for_update(of=Account)
        return list(self._db.execute(stmt).scalars().all())
