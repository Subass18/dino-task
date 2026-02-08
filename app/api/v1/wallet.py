from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas import (
    TopUpRequest,
    BonusRequest,
    SpendRequest,
    BalanceResponse,
    TransactionResponse,
)
from app.services import WalletService

router = APIRouter()

ERROR_MAP = {
    "unknown asset": (404, "Unknown asset type"),
    "account not found": (404, "User account not found"),
    "insufficient balance": (400, "Insufficient balance"),
    "idempotency_key_conflict": (409, "Duplicate idempotency key, retry later"),
}


def _handle_error(error_code: str) -> None:
    status, detail = ERROR_MAP.get(error_code, (400, error_code))
    raise HTTPException(status_code=status, detail=detail)


@router.post("/topup", response_model=TransactionResponse)
def topup(req: TopUpRequest, db: Session = Depends(get_db)):
    result = WalletService(db).topup(
        req.idempotency_key, req.user_id, req.asset_code, req.amount
    )
    if not result.success and result.error_code:
        _handle_error(result.error_code)
    return TransactionResponse(
        transaction_id=result.transaction_id or 0,
        type="topup",
        success=True,
        balance_after=result.balance_after,
    )


@router.post("/bonus", response_model=TransactionResponse)
def bonus(req: BonusRequest, db: Session = Depends(get_db)):
    result = WalletService(db).bonus(
        req.idempotency_key, req.user_id, req.asset_code, req.amount
    )
    if not result.success and result.error_code:
        _handle_error(result.error_code)
    return TransactionResponse(
        transaction_id=result.transaction_id or 0,
        type="bonus",
        success=True,
        balance_after=result.balance_after,
    )


@router.post("/spend", response_model=TransactionResponse)
def spend(req: SpendRequest, db: Session = Depends(get_db)):
    result = WalletService(db).spend(
        req.idempotency_key, req.user_id, req.asset_code, req.amount
    )
    if not result.success and result.error_code:
        _handle_error(result.error_code)
    return TransactionResponse(
        transaction_id=result.transaction_id or 0,
        type="spend",
        success=True,
        balance_after=result.balance_after,
    )


@router.get("/balance/{user_id}/{asset_code}", response_model=BalanceResponse)
def get_balance(user_id: str, asset_code: str, db: Session = Depends(get_db)):
    result = WalletService(db).get_balance(user_id, asset_code)
    if not result.success and result.error_code:
        _handle_error(result.error_code)
    return BalanceResponse(
        account_id=result.account_id or 0,
        asset_code=asset_code,
        balance=result.balance_after or 0,
    )
