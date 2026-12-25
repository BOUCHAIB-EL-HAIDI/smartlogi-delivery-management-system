from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_roles
from app.modules.zones.schemas import ZoneCreate, ZoneResponse, ZoneUpdate
from app.modules.zones.service import ZoneService

router = APIRouter(
    prefix="/zones",
    tags=["Zones"],
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
service = ZoneService()


@router.post(
    "/",
    response_model=ZoneResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a delivery zone",
)
def create_zone(payload: ZoneCreate, db: Session = Depends(get_db)) -> ZoneResponse:
    return service.create_zone(db, payload)


@router.get(
    "/",
    response_model=list[ZoneResponse],
    summary="List delivery zones",
)
def list_zones(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[ZoneResponse]:
    return service.list_zones(db, skip=skip, limit=limit)


@router.get(
    "/{zone_id}",
    response_model=ZoneResponse,
    summary="Get a delivery zone by ID",
)
def get_zone(zone_id: int, db: Session = Depends(get_db)) -> ZoneResponse:
    return service.get_zone(db, zone_id)


@router.put(
    "/{zone_id}",
    response_model=ZoneResponse,
    summary="Update a delivery zone",
)
def update_zone(
    zone_id: int,
    payload: ZoneUpdate,
    db: Session = Depends(get_db),
) -> ZoneResponse:
    return service.update_zone(db, zone_id, payload)


@router.delete(
    "/{zone_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a delivery zone",
)
def delete_zone(zone_id: int, db: Session = Depends(get_db)) -> None:
    service.delete_zone(db, zone_id)
