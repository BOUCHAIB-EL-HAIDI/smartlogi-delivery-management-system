from fastapi import APIRouter
from app.modules.parcels.router import router as parcels_router

api_router = APIRouter()

api_router.include_router(parcels_router)
