from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, DuplicateResourceException, NotFoundException
from app.modules.clients.mapper import to_client_response
from app.modules.clients.models import ClientExpediteur
from app.modules.clients.repository import ClientRepository
from app.modules.clients.schemas import ClientCreate, ClientResponse, ClientUpdate


class ClientService:
    """Business logic for managing sender clients."""

    def __init__(self, repository: ClientRepository | None = None):
        self.repository = repository or ClientRepository()

    def create_client(self, db: Session, payload: ClientCreate) -> ClientResponse:
        if self.repository.get_by_email(db, payload.email):
            raise DuplicateResourceException(
                f"Client with email '{payload.email}' already exists"
            )
        client = ClientExpediteur(**payload.model_dump())
        created = self.repository.create(db, client)
        return to_client_response(created)

    def get_client(self, db: Session, client_id: int) -> ClientResponse:
        client = self.repository.get_by_id(db, client_id)
        if not client:
            raise NotFoundException(f"Client {client_id} not found")
        return to_client_response(client)

    def list_clients(
        self, db: Session, skip: int = 0, limit: int = 100
    ) -> list[ClientResponse]:
        clients = self.repository.get_all(db, skip=skip, limit=limit)
        return [to_client_response(c) for c in clients]

    def update_client(
        self, db: Session, client_id: int, payload: ClientUpdate
    ) -> ClientResponse:
        client = self.repository.get_by_id(db, client_id)
        if not client:
            raise NotFoundException(f"Client {client_id} not found")

        update_data = payload.model_dump(exclude_unset=True)
        if "email" in update_data and update_data["email"] != client.email:
            if self.repository.get_by_email(db, update_data["email"]):
                raise DuplicateResourceException(
                    f"Client with email '{update_data['email']}' already exists"
                )

        updated = self.repository.update(db, client, update_data)
        return to_client_response(updated)

    def delete_client(self, db: Session, client_id: int) -> None:
        client = self.repository.get_by_id(db, client_id)
        if not client:
            raise NotFoundException(f"Client {client_id} not found")
        if self.repository.has_parcels(db, client_id):
            raise ConflictException(
                f"Cannot delete client {client_id} because they have associated parcels"
            )
        self.repository.delete(db, client)
