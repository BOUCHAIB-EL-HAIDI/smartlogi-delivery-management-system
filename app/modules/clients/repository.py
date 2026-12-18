from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.clients.models import ClientExpediteur
from app.modules.parcels.models import Colis


class ClientRepository:
    """Database access layer for sender clients."""

    def create(self, db: Session, client: ClientExpediteur) -> ClientExpediteur:
        db.add(client)
        db.commit()
        db.refresh(client)
        return client

    def get_by_id(self, db: Session, client_id: int) -> ClientExpediteur | None:
        return db.get(ClientExpediteur, client_id)

    def get_by_email(self, db: Session, email: str) -> ClientExpediteur | None:
        stmt = select(ClientExpediteur).where(ClientExpediteur.email == email)
        return db.scalar(stmt)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> list[ClientExpediteur]:
        stmt = select(ClientExpediteur).order_by(ClientExpediteur.id).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def update(self, db: Session, client: ClientExpediteur, data: dict) -> ClientExpediteur:
        for field, value in data.items():
            setattr(client, field, value)
        db.commit()
        db.refresh(client)
        return client

    def delete(self, db: Session, client: ClientExpediteur) -> None:
        db.delete(client)
        db.commit()

    def has_parcels(self, db: Session, client_id: int) -> bool:
        stmt = select(Colis.id).where(Colis.id_client_expediteur == client_id).limit(1)
        return db.scalar(stmt) is not None
