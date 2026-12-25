from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.chatbot.router import router as chatbot_router
from app.modules.clients.router import router as clients_router
from app.modules.delivery_history.router import router as delivery_history_router
from app.modules.drivers.router import router as drivers_router
from app.modules.parcels.router import public_router as public_parcels_router
from app.modules.parcels.router import router as parcels_router
from app.modules.recipients.router import router as recipients_router
from app.modules.zones.router import router as zones_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(public_parcels_router)
api_router.include_router(clients_router)
api_router.include_router(recipients_router)
api_router.include_router(zones_router)
api_router.include_router(drivers_router)
api_router.include_router(parcels_router)
api_router.include_router(delivery_history_router)
api_router.include_router(chatbot_router)
