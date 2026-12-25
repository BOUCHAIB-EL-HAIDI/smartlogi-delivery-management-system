from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.auth.models import Utilisateur


class AuthRepository:
    """Database access layer for user accounts."""

    def get_by_id(self, db: Session, user_id: int) -> Utilisateur | None:
        return db.get(Utilisateur, user_id)

    def get_by_email(self, db: Session, email: str) -> Utilisateur | None:
        stmt = select(Utilisateur).where(Utilisateur.email == email)
        return db.scalar(stmt)

    def create(
        self, db: Session, user: Utilisateur, *, commit: bool = True
    ) -> Utilisateur:
        db.add(user)
        if commit:
            db.commit()
            db.refresh(user)
        return user
