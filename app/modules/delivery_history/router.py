from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db, require_roles
from app.core.exceptions import NotFoundException
from app.modules.auth.models import Utilisateur
from app.modules.delivery_history.schemas import DeliveryHistoryResponse
from app.modules.delivery_history.service import DeliveryHistoryService
from app.modules.parcels.models import Colis
from app.modules.parcels.service import ParcelService

router = APIRouter(prefix="/delivery-history", tags=["Delivery History"])
service = DeliveryHistoryService()
parcel_service = ParcelService()


@router.get(
    "/",
    response_model=list[DeliveryHistoryResponse],
    summary="List all delivery history records",
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
def list_delivery_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[DeliveryHistoryResponse]:
    return service.list_all_history(db, skip=skip, limit=limit)


@router.get(
    "/parcel/{parcel_id}",
    response_model=list[DeliveryHistoryResponse],
    summary="Get chronological delivery history for a parcel",
)
def get_parcel_history(
    parcel_id: int,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(get_current_user),
) -> list[DeliveryHistoryResponse]:
    parcel = db.get(Colis, parcel_id)
    if not parcel:
        raise NotFoundException(f"Parcel {parcel_id} not found")
    parcel_service.ensure_can_access_parcel(parcel, current_user)
    return service.get_parcel_history(db, parcel_id)
