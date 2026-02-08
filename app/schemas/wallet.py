from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class BalanceResponse(BaseModel):
    account_id: int
    asset_code: str
    balance: Decimal


class TransactionRequest(BaseModel):
    idempotency_key: str = Field(..., min_length=1, max_length=128)
    user_id: str = Field(..., min_length=1, max_length=64)
    asset_code: str = Field(..., min_length=1, max_length=32)
    amount: Decimal = Field(..., gt=0)


class TopUpRequest(TransactionRequest):
    pass


class BonusRequest(TransactionRequest):
    pass


class SpendRequest(TransactionRequest):
    pass


class TransactionResponse(BaseModel):
    transaction_id: int
    type: str
    success: bool
    balance_after: Optional[Decimal] = None
