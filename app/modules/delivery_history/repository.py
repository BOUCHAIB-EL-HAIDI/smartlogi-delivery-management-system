from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.delivery_history.models import HistoriqueLivraison


class DeliveryHistoryRepository:
    """Database access layer for delivery history records."""

    def add_entry(
        self, db: Session, entry: HistoriqueLivraison, commit: bool = False
    ) -> HistoriqueLivraison:
        db.add(entry)
        if commit:
            db.commit()
            db.refresh(entry)
        return entry

    def get_by_parcel_id(
        self, db: Session, parcel_id: int
    ) -> list[HistoriqueLivraison]:
        stmt = (
            select(HistoriqueLivraison)
            .where(HistoriqueLivraison.id_colis == parcel_id)
            .order_by(HistoriqueLivraison.date_changement.asc(), HistoriqueLivraison.id.asc())
        )
        return list(db.scalars(stmt).all())

    def get_all(
        self, db: Session, skip: int = 0, limit: int = 100
    ) -> list[HistoriqueLivraison]:
        stmt = (
            select(HistoriqueLivraison)
            .order_by(HistoriqueLivraison.date_changement.desc(), HistoriqueLivraison.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt).all())
