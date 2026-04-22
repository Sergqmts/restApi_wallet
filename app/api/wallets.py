from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db, Wallet
from app.schemas.wallet import WalletResponse, OperationRequest, OperationResponse
import uuid

router = APIRouter()


async def get_wallet_or_404(session: AsyncSession, wallet_id: str):
    result = await session.execute(
        select(Wallet).where(Wallet.id == wallet_id)
    )
    wallet = result.scalar_one_or_none()
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Wallet {wallet_id} not found"
        )
    return wallet


@router.post("/wallets/{wallet_id}/operation", response_model=OperationResponse)
async def process_operation(
    wallet_id: str,
    operation: OperationRequest,
    session: AsyncSession = Depends(get_db)
):
    result = await session.execute(
        select(Wallet).where(Wallet.id == wallet_id).with_for_update()
    )
    wallet = result.scalar_one_or_none()
    
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Wallet {wallet_id} not found"
        )
    
    if operation.operation_type == "DEPOSIT":
        wallet.balance += operation.amount
    else:
        if wallet.balance < operation.amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient funds"
            )
        wallet.balance -= operation.amount
    
    await session.commit()
    await session.refresh(wallet)
    
    return OperationResponse(
        wallet_id=wallet.id,
        operation_type=operation.operation_type,
        amount=operation.amount,
        balance=wallet.balance
    )


@router.get("/wallets/{wallet_id}", response_model=WalletResponse)
async def get_wallet_balance(
    wallet_id: str,
    session: AsyncSession = Depends(get_db)
):
    wallet = await get_wallet_or_404(session, wallet_id)
    return WalletResponse(id=wallet.id, balance=wallet.balance)


@router.post("/wallets", response_model=WalletResponse, status_code=status.HTTP_201_CREATED)
async def create_wallet(
    session: AsyncSession = Depends(get_db)
):
    wallet = Wallet(id=str(uuid.uuid4()), balance=0.0)
    session.add(wallet)
    await session.commit()
    await session.refresh(wallet)
    return WalletResponse(id=wallet.id, balance=wallet.balance)