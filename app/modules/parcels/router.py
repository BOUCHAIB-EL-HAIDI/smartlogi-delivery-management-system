from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_db, require_roles
from app.core.exceptions import ForbiddenException, NotFoundException
from app.modules.auth.models import Utilisateur
from app.modules.parcels.schemas import (
    PaginatedParcelResponse,
    ParcelAssignDriver,
    ParcelCreate,
    ParcelDeliverRequest,
    ParcelPriority,
    ParcelResponse,
    ParcelStatus,
    ParcelStatusAction,
    ParcelStatusUpdate,
    ParcelTrackingResponse,
    ParcelUpdate,
    PublicParcelStatusResponse,
)
from app.modules.parcels.service import ParcelService

router = APIRouter(prefix="/parcels", tags=["Parcels"])
public_router = APIRouter(prefix="/public/colis", tags=["Public Tracking"])
service = ParcelService()


def _get_parcel_or_404(db: Session, parcel_id: int):
    parcel = service.repository.get_by_id(db, parcel_id)
    if not parcel:
        raise NotFoundException(f"Parcel {parcel_id} not found")
    return parcel


@public_router.get(
    "/{parcel_id}/statut",
    response_model=PublicParcelStatusResponse,
    summary="Publicly check a parcel status (no authentication required)",
)
def get_public_parcel_status(
    parcel_id: int,
    db: Session = Depends(get_db),
) -> PublicParcelStatusResponse:
    return service.get_public_status(db, parcel_id)


@router.post(
    "/",
    response_model=ParcelResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a parcel and its initial history record",
)
def create_parcel(
    payload: ParcelCreate,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(
        require_roles("GESTIONNAIRE", "CLIENT_EXPEDITEUR")
    ),
) -> ParcelResponse:
    if (
        current_user.role == "CLIENT_EXPEDITEUR"
        and payload.id_client_expediteur != current_user.id_client_expediteur
    ):
        raise ForbiddenException("You can only create parcels for your own account")
    return service.create_parcel(db, payload)


@router.get(
    "/",
    response_model=PaginatedParcelResponse,
    summary="List parcels with filtering, search, sorting, and pagination",
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
def list_parcels(
    statut: ParcelStatus | None = Query(default=None),
    zone_id: int | None = Query(default=None, gt=0),
    ville_destination: str | None = Query(default=None, min_length=1),
    priorite: ParcelPriority | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1),
    sort_by: Literal["date_creation", "priorite", "statut"] = Query(
        default="date_creation"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedParcelResponse:
    return service.list_parcels(
        db,
        statut=statut,
        zone_id=zone_id,
        ville_destination=ville_destination,
        priorite=priorite,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/track/{tracking_number}",
    response_model=ParcelTrackingResponse,
    summary="Track a parcel by its tracking number",
)
def track_parcel(
    tracking_number: str,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(get_current_user),
) -> ParcelTrackingResponse:
    parcel = service.repository.get_by_tracking_number(db, tracking_number)
    if not parcel:
        raise NotFoundException(
            f"Parcel with tracking number '{tracking_number}' not found"
        )
    service.ensure_can_access_parcel(parcel, current_user)
    return service.track_parcel(db, tracking_number)


@router.get(
    "/sender/{client_id}",
    response_model=list[ParcelResponse],
    summary="List parcels for a specific sender client",
)
def list_sender_parcels(
    client_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(
        require_roles("GESTIONNAIRE", "CLIENT_EXPEDITEUR")
    ),
) -> list[ParcelResponse]:
    if (
        current_user.role == "CLIENT_EXPEDITEUR"
        and client_id != current_user.id_client_expediteur
    ):
        raise ForbiddenException("You can only view your own parcels")
    return service.list_sender_parcels(db, client_id, skip=skip, limit=limit)


@router.get(
    "/driver/{driver_id}",
    response_model=list[ParcelResponse],
    summary="List parcels assigned to a specific driver",
)
def list_driver_parcels(
    driver_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(require_roles("GESTIONNAIRE", "LIVREUR")),
) -> list[ParcelResponse]:
    if current_user.role == "LIVREUR" and driver_id != current_user.id_livreur:
        raise ForbiddenException("You can only view parcels assigned to you")
    return service.list_driver_parcels(db, driver_id, skip=skip, limit=limit)


@router.get(
    "/{parcel_id}",
    response_model=ParcelResponse,
    summary="Get a parcel by ID",
)
def get_parcel(
    parcel_id: int,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(get_current_user),
) -> ParcelResponse:
    parcel = _get_parcel_or_404(db, parcel_id)
    service.ensure_can_access_parcel(parcel, current_user)
    return service.get_parcel(db, parcel_id)


@router.put(
    "/{parcel_id}",
    response_model=ParcelResponse,
    summary="Update parcel details",
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
def update_parcel(
    parcel_id: int,
    payload: ParcelUpdate,
    db: Session = Depends(get_db),
) -> ParcelResponse:
    return service.update_parcel(db, parcel_id, payload)


@router.delete(
    "/{parcel_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a parcel (only allowed before collection)",
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
def delete_parcel(parcel_id: int, db: Session = Depends(get_db)) -> None:
    service.delete_parcel(db, parcel_id)


@router.patch(
    "/{parcel_id}/assign-driver",
    response_model=ParcelResponse,
    summary="Assign a parcel to a driver in the same zone",
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
def assign_driver(
    parcel_id: int,
    payload: ParcelAssignDriver,
    db: Session = Depends(get_db),
) -> ParcelResponse:
    return service.assign_driver(db, parcel_id, payload.id_livreur)


@router.patch(
    "/{parcel_id}/status",
    response_model=ParcelResponse,
    summary="Transition a parcel status and record history",
)
def update_parcel_status(
    parcel_id: int,
    payload: ParcelStatusUpdate,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(require_roles("GESTIONNAIRE", "LIVREUR")),
) -> ParcelResponse:
    parcel = _get_parcel_or_404(db, parcel_id)
    service.ensure_can_update_parcel_status(parcel, current_user)
    return service.transition_status(
        db,
        parcel_id=parcel_id,
        new_status=payload.statut,
        commentaire=payload.commentaire,
        preuve_livraison=payload.preuve_livraison,
    )


@router.patch(
    "/{parcel_id}/collect",
    response_model=ParcelResponse,
    summary="Mark parcel as collected",
)
def collect_parcel(
    parcel_id: int,
    payload: ParcelStatusAction | None = None,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(require_roles("GESTIONNAIRE", "LIVREUR")),
) -> ParcelResponse:
    parcel = _get_parcel_or_404(db, parcel_id)
    service.ensure_can_update_parcel_status(parcel, current_user)
    return service.transition_status(
        db,
        parcel_id=parcel_id,
        new_status="collecté",
        commentaire=payload.commentaire if payload else None,
    )


@router.patch(
    "/{parcel_id}/in-stock",
    response_model=ParcelResponse,
    summary="Mark parcel as in stock",
)
def mark_parcel_in_stock(
    parcel_id: int,
    payload: ParcelStatusAction | None = None,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(require_roles("GESTIONNAIRE", "LIVREUR")),
) -> ParcelResponse:
    parcel = _get_parcel_or_404(db, parcel_id)
    service.ensure_can_update_parcel_status(parcel, current_user)
    return service.transition_status(
        db,
        parcel_id=parcel_id,
        new_status="en stock",
        commentaire=payload.commentaire if payload else None,
    )


@router.patch(
    "/{parcel_id}/in-transit",
    response_model=ParcelResponse,
    summary="Mark parcel as in transit",
)
def mark_parcel_in_transit(
    parcel_id: int,
    payload: ParcelStatusAction | None = None,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(require_roles("GESTIONNAIRE", "LIVREUR")),
) -> ParcelResponse:
    parcel = _get_parcel_or_404(db, parcel_id)
    service.ensure_can_update_parcel_status(parcel, current_user)
    return service.transition_status(
        db,
        parcel_id=parcel_id,
        new_status="en transit",
        commentaire=payload.commentaire if payload else None,
    )


@router.patch(
    "/{parcel_id}/deliver",
    response_model=ParcelResponse,
    summary="Mark parcel as delivered (requires delivery proof)",
)
def deliver_parcel(
    parcel_id: int,
    payload: ParcelDeliverRequest,
    db: Session = Depends(get_db),
    current_user: Utilisateur = Depends(require_roles("GESTIONNAIRE", "LIVREUR")),
) -> ParcelResponse:
    parcel = _get_parcel_or_404(db, parcel_id)
    service.ensure_can_update_parcel_status(parcel, current_user)
    return service.transition_status(
        db,
        parcel_id=parcel_id,
        new_status="livré",
        commentaire=payload.commentaire,
        preuve_livraison=payload.preuve_livraison,
    )
