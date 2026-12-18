from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.drivers.models import Livreur
from app.modules.parcels.models import Colis


class DriverRepository:
    """Database access layer for drivers."""

    def create(self, db: Session, driver: Livreur) -> Livreur:
        db.add(driver)
        db.commit()
        db.refresh(driver)
        return driver

    def get_by_id(self, db: Session, driver_id: int) -> Livreur | None:
        return db.get(Livreur, driver_id)

    def get_all(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        zone_id: int | None = None,
        search: str | None = None,
    ) -> list[Livreur]:
        stmt = select(Livreur)
        if zone_id is not None:
            stmt = stmt.where(Livreur.id_zone == zone_id)
        if search:
            pattern = f"%{search}%"
            stmt = stmt.where(
                or_(
                    Livreur.nom.ilike(pattern),
                    Livreur.prenom.ilike(pattern),
                    Livreur.vehicule.ilike(pattern),
                )
            )
        stmt = stmt.order_by(Livreur.id).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def update(self, db: Session, driver: Livreur, data: dict) -> Livreur:
        for field, value in data.items():
            setattr(driver, field, value)
        db.commit()
        db.refresh(driver)
        return driver

    def delete(self, db: Session, driver: Livreur) -> None:
        db.delete(driver)
        db.commit()

    def has_parcels(self, db: Session, driver_id: int) -> bool:
        stmt = select(Colis.id).where(Colis.id_livreur == driver_id).limit(1)
        return db.scalar(stmt) is not None
