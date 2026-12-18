from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.parcels.models import Colis
from app.modules.recipients.models import Destinataire


class RecipientRepository:
    """Database access layer for recipients."""

    def create(self, db: Session, recipient: Destinataire) -> Destinataire:
        db.add(recipient)
        db.commit()
        db.refresh(recipient)
        return recipient

    def get_by_id(self, db: Session, recipient_id: int) -> Destinataire | None:
        return db.get(Destinataire, recipient_id)

    def get_by_email(self, db: Session, email: str) -> Destinataire | None:
        stmt = select(Destinataire).where(Destinataire.email == email)
        return db.scalar(stmt)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> list[Destinataire]:
        stmt = select(Destinataire).order_by(Destinataire.id).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def update(self, db: Session, recipient: Destinataire, data: dict) -> Destinataire:
        for field, value in data.items():
            setattr(recipient, field, value)
        db.commit()
        db.refresh(recipient)
        return recipient

    def delete(self, db: Session, recipient: Destinataire) -> None:
        db.delete(recipient)
        db.commit()

    def has_parcels(self, db: Session, recipient_id: int) -> bool:
        stmt = select(Colis.id).where(Colis.id_destinataire == recipient_id).limit(1)
        return db.scalar(stmt) is not None
