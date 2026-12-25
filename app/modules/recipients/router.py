from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_roles
from app.modules.recipients.schemas import RecipientCreate, RecipientResponse, RecipientUpdate
from app.modules.recipients.service import RecipientService

router = APIRouter(
    prefix="/recipients",
    tags=["Recipients"],
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
service = RecipientService()


@router.post(
    "/",
    response_model=RecipientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a recipient",
)
def create_recipient(
    payload: RecipientCreate, db: Session = Depends(get_db)
) -> RecipientResponse:
    return service.create_recipient(db, payload)


@router.get(
    "/",
    response_model=list[RecipientResponse],
    summary="List recipients",
)
def list_recipients(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[RecipientResponse]:
    return service.list_recipients(db, skip=skip, limit=limit)


@router.get(
    "/{recipient_id}",
    response_model=RecipientResponse,
    summary="Get a recipient by ID",
)
def get_recipient(recipient_id: int, db: Session = Depends(get_db)) -> RecipientResponse:
    return service.get_recipient(db, recipient_id)


@router.put(
    "/{recipient_id}",
    response_model=RecipientResponse,
    summary="Update a recipient",
)
def update_recipient(
    recipient_id: int,
    payload: RecipientUpdate,
    db: Session = Depends(get_db),
) -> RecipientResponse:
    return service.update_recipient(db, recipient_id, payload)


@router.delete(
    "/{recipient_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a recipient",
)
def delete_recipient(recipient_id: int, db: Session = Depends(get_db)) -> None:
    service.delete_recipient(db, recipient_id)
