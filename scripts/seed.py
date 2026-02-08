import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from decimal import Decimal
from sqlalchemy import select
from app.core.database import SessionLocal, init_db
from app.models import AssetType, Account, LedgerTransaction, LedgerEntry, OwnerType, TransactionType


def seed():
    init_db()
    db = SessionLocal()
    try:
        if db.execute(select(AssetType)).scalars().first():
            print("Data already seeded, skipping.")
            return
        gold = AssetType(code="GOLD", name="Gold Coins")
        diamonds = AssetType(code="DIAMONDS", name="Diamonds")
        points = AssetType(code="POINTS", name="Loyalty Points")
        db.add_all([gold, diamonds, points])
        db.flush()
        t_gold = Account(owner_type=OwnerType.system, owner_id="treasury", asset_type_id=gold.id)
        t_diamonds = Account(owner_type=OwnerType.system, owner_id="treasury", asset_type_id=diamonds.id)
        t_points = Account(owner_type=OwnerType.system, owner_id="treasury", asset_type_id=points.id)
        db.add_all([t_gold, t_diamonds, t_points])
        db.flush()
        u1_gold = Account(owner_type=OwnerType.user, owner_id="user1", asset_type_id=gold.id)
        u2_gold = Account(owner_type=OwnerType.user, owner_id="user2", asset_type_id=gold.id)
        db.add_all([u1_gold, u2_gold])
        db.flush()
        txn1 = LedgerTransaction(type=TransactionType.bonus, idempotency_key_id=None)
        db.add(txn1)
        db.flush()
        db.add(LedgerEntry(transaction_id=txn1.id, account_id=t_gold.id, amount=Decimal("-100")))
        db.add(LedgerEntry(transaction_id=txn1.id, account_id=u1_gold.id, amount=Decimal("100")))
        txn2 = LedgerTransaction(type=TransactionType.bonus, idempotency_key_id=None)
        db.add(txn2)
        db.flush()
        db.add(LedgerEntry(transaction_id=txn2.id, account_id=t_gold.id, amount=Decimal("-50")))
        db.add(LedgerEntry(transaction_id=txn2.id, account_id=u2_gold.id, amount=Decimal("50")))
        db.commit()
        print("Seed completed: asset types, treasury, user1 (100 GOLD), user2 (50 GOLD).")
    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
