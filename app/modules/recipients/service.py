from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, DuplicateResourceException, NotFoundException
from app.modules.recipients.mapper import to_recipient_response
from app.modules.recipients.models import Destinataire
from app.modules.recipients.repository import RecipientRepository
from app.modules.recipients.schemas import RecipientCreate, RecipientResponse, RecipientUpdate


class RecipientService:
    """Business logic for managing recipients."""

    def __init__(self, repository: RecipientRepository | None = None):
        self.repository = repository or RecipientRepository()

    def create_recipient(self, db: Session, payload: RecipientCreate) -> RecipientResponse:
        if self.repository.get_by_email(db, payload.email):
            raise DuplicateResourceException(
                f"Recipient with email '{payload.email}' already exists"
            )
        recipient = Destinataire(**payload.model_dump())
        created = self.repository.create(db, recipient)
        return to_recipient_response(created)

    def get_recipient(self, db: Session, recipient_id: int) -> RecipientResponse:
        recipient = self.repository.get_by_id(db, recipient_id)
        if not recipient:
            raise NotFoundException(f"Recipient {recipient_id} not found")
        return to_recipient_response(recipient)

    def list_recipients(
        self, db: Session, skip: int = 0, limit: int = 100
    ) -> list[RecipientResponse]:
        recipients = self.repository.get_all(db, skip=skip, limit=limit)
        return [to_recipient_response(r) for r in recipients]

    def update_recipient(
        self, db: Session, recipient_id: int, payload: RecipientUpdate
    ) -> RecipientResponse:
        recipient = self.repository.get_by_id(db, recipient_id)
        if not recipient:
            raise NotFoundException(f"Recipient {recipient_id} not found")

        update_data = payload.model_dump(exclude_unset=True)
        if "email" in update_data and update_data["email"] != recipient.email:
            if self.repository.get_by_email(db, update_data["email"]):
                raise DuplicateResourceException(
                    f"Recipient with email '{update_data['email']}' already exists"
                )

        updated = self.repository.update(db, recipient, update_data)
        return to_recipient_response(updated)

    def delete_recipient(self, db: Session, recipient_id: int) -> None:
        recipient = self.repository.get_by_id(db, recipient_id)
        if not recipient:
            raise NotFoundException(f"Recipient {recipient_id} not found")
        if self.repository.has_parcels(db, recipient_id):
            raise ConflictException(
                f"Cannot delete recipient {recipient_id} because they have associated parcels"
            )
        self.repository.delete(db, recipient)
