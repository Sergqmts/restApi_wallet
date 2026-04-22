from pydantic import BaseModel, Field
from typing import Literal


class OperationRequest(BaseModel):
    operation_type: Literal["DEPOSIT", "WITHDRAW"]
    amount: float = Field(gt=0, description="Amount must be positive")


class WalletResponse(BaseModel):
    id: str
    balance: float

    class Config:
        from_attributes = True


class OperationResponse(BaseModel):
    wallet_id: str
    operation_type: str
    amount: float
    balance: float