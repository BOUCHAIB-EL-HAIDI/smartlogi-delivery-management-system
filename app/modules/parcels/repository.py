from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.clients.models import ClientExpediteur
from app.modules.parcels.models import Colis
from app.modules.recipients.models import Destinataire


class ParcelRepository:
    """Database access layer for parcels."""

    SORT_COLUMNS = {
        "date_creation": Colis.date_creation,
        "priorite": Colis.priorite,
        "statut": Colis.statut,
    }

    def create(self, db: Session, parcel: Colis, commit: bool = False) -> Colis:
        db.add(parcel)
        if commit:
            db.commit()
            db.refresh(parcel)
        return parcel

    def get_by_id(self, db: Session, parcel_id: int) -> Colis | None:
        return db.get(Colis, parcel_id)

    def get_by_tracking_number(self, db: Session, tracking_number: str) -> Colis | None:
        stmt = select(Colis).where(Colis.tracking_number == tracking_number)
        return db.scalar(stmt)

    def get_by_sender_id(
        self, db: Session, client_id: int, skip: int = 0, limit: int = 100
    ) -> list[Colis]:
        stmt = (
            select(Colis)
            .where(Colis.id_client_expediteur == client_id)
            .order_by(Colis.date_creation.desc(), Colis.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt).all())

    def get_by_driver_id(
        self, db: Session, driver_id: int, skip: int = 0, limit: int = 100
    ) -> list[Colis]:
        stmt = (
            select(Colis)
            .where(Colis.id_livreur == driver_id)
            .order_by(Colis.date_creation.desc(), Colis.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(stmt).all())

    def list_filtered(
        self,
        db: Session,
        *,
        statut: str | None = None,
        zone_id: int | None = None,
        ville_destination: str | None = None,
        priorite: str | None = None,
        search: str | None = None,
        sort_by: str = "date_creation",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Colis], int]:
        stmt = select(Colis)

        if search:
            pattern = f"%{search}%"
            stmt = (
                stmt.join(Colis.client_expediteur)
                .join(Colis.destinataire)
                .where(
                    or_(
                        Colis.tracking_number.ilike(pattern),
                        Colis.description.ilike(pattern),
                        ClientExpediteur.nom.ilike(pattern),
                        ClientExpediteur.prenom.ilike(pattern),
                        ClientExpediteur.email.ilike(pattern),
                        Destinataire.nom.ilike(pattern),
                        Destinataire.prenom.ilike(pattern),
                        Destinataire.email.ilike(pattern),
                    )
                )
            )

        if statut is not None:
            stmt = stmt.where(Colis.statut == statut)
        if zone_id is not None:
            stmt = stmt.where(Colis.id_zone == zone_id)
        if ville_destination is not None:
            stmt = stmt.where(Colis.ville_destination.ilike(f"%{ville_destination}%"))
        if priorite is not None:
            stmt = stmt.where(Colis.priorite == priorite)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_records = db.scalar(count_stmt) or 0

        sort_column = self.SORT_COLUMNS.get(sort_by, Colis.date_creation)
        order_expr = sort_column.asc() if sort_order == "asc" else sort_column.desc()
        offset = (page - 1) * page_size

        items = list(
            db.scalars(
                stmt.order_by(order_expr, Colis.id.desc()).offset(offset).limit(page_size)
            ).all()
        )
        return items, total_records

    def update(
        self, db: Session, parcel: Colis, data: dict, commit: bool = True
    ) -> Colis:
        for field, value in data.items():
            setattr(parcel, field, value)
        if commit:
            db.commit()
            db.refresh(parcel)
        return parcel

    def delete(self, db: Session, parcel: Colis) -> None:
        db.delete(parcel)
        db.commit()
