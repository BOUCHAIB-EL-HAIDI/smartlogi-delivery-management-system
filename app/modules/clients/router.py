from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, require_roles
from app.modules.clients.schemas import ClientCreate, ClientResponse, ClientUpdate
from app.modules.clients.service import ClientService

router = APIRouter(
    prefix="/clients",
    tags=["Clients"],
    dependencies=[Depends(require_roles("GESTIONNAIRE"))],
)
service = ClientService()


@router.post(
    "/",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a sender client",
)
def create_client(payload: ClientCreate, db: Session = Depends(get_db)) -> ClientResponse:
    return service.create_client(db, payload)


@router.get(
    "/",
    response_model=list[ClientResponse],
    summary="List sender clients",
)
def list_clients(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[ClientResponse]:
    return service.list_clients(db, skip=skip, limit=limit)


@router.get(
    "/{client_id}",
    response_model=ClientResponse,
    summary="Get a sender client by ID",
)
def get_client(client_id: int, db: Session = Depends(get_db)) -> ClientResponse:
    return service.get_client(db, client_id)


@router.put(
    "/{client_id}",
    response_model=ClientResponse,
    summary="Update a sender client",
)
def update_client(
    client_id: int,
    payload: ClientUpdate,
    db: Session = Depends(get_db),
) -> ClientResponse:
    return service.update_client(db, client_id, payload)


@router.delete(
    "/{client_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a sender client",
)
def delete_client(client_id: int, db: Session = Depends(get_db)) -> None:
    service.delete_client(db, client_id)
