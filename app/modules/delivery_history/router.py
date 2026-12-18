from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.modules.delivery_history.schemas import DeliveryHistoryResponse
from app.modules.delivery_history.service import DeliveryHistoryService

router = APIRouter(prefix="/delivery-history", tags=["Delivery History"])
service = DeliveryHistoryService()


@router.get(
    "/",
    response_model=list[DeliveryHistoryResponse],
    summary="List all delivery history records",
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
    parcel_id: int, db: Session = Depends(get_db)
) -> list[DeliveryHistoryResponse]:
    return service.get_parcel_history(db, parcel_id)
