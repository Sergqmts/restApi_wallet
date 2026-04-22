from fastapi import APIRouter
from app.api.wallets import router as wallets_router

router = APIRouter()
router.include_router(wallets_router)