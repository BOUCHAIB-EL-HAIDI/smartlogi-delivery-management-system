from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_roles
from app.modules.drivers.schemas import DriverCreate, DriverResponse, DriverUpdate
from app.modules.drivers.service import DriverService

router = APIRouter(
    prefix="/drivers",
    tags=["Drivers"],
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
service = DriverService()


@router.post(
    "/",
    response_model=DriverResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a delivery driver",
)
def create_driver(payload: DriverCreate, db: Session = Depends(get_db)) -> DriverResponse:
    return service.create_driver(db, payload)


@router.get(
    "/",
    response_model=list[DriverResponse],
    summary="List or search delivery drivers",
)
def list_drivers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    zone_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, min_length=1),
    db: Session = Depends(get_db),
) -> list[DriverResponse]:
    return service.list_drivers(
        db, skip=skip, limit=limit, zone_id=zone_id, search=search
    )


@router.get(
    "/{driver_id}",
    response_model=DriverResponse,
    summary="Get a driver by ID",
)
def get_driver(driver_id: int, db: Session = Depends(get_db)) -> DriverResponse:
    return service.get_driver(db, driver_id)


@router.put(
    "/{driver_id}",
    response_model=DriverResponse,
    summary="Update a driver",
)
def update_driver(
    driver_id: int,
    payload: DriverUpdate,
    db: Session = Depends(get_db),
) -> DriverResponse:
    return service.update_driver(db, driver_id, payload)


@router.delete(
    "/{driver_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a driver",
)
def delete_driver(driver_id: int, db: Session = Depends(get_db)) -> None:
    service.delete_driver(db, driver_id)
