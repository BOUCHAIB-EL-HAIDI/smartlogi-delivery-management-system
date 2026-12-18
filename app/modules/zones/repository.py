from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.drivers.models import Livreur
from app.modules.parcels.models import Colis
from app.modules.zones.models import Zone


class ZoneRepository:
    """Database access layer for delivery zones."""

    def create(self, db: Session, zone: Zone) -> Zone:
        db.add(zone)
        db.commit()
        db.refresh(zone)
        return zone

    def get_by_id(self, db: Session, zone_id: int) -> Zone | None:
        return db.get(Zone, zone_id)

    def get_by_postal_code(self, db: Session, code_postal: str) -> Zone | None:
        stmt = select(Zone).where(Zone.code_postal == code_postal)
        return db.scalar(stmt)

    def get_all(self, db: Session, skip: int = 0, limit: int = 100) -> list[Zone]:
        stmt = select(Zone).order_by(Zone.id).offset(skip).limit(limit)
        return list(db.scalars(stmt).all())

    def update(self, db: Session, zone: Zone, data: dict) -> Zone:
        for field, value in data.items():
            setattr(zone, field, value)
        db.commit()
        db.refresh(zone)
        return zone

    def delete(self, db: Session, zone: Zone) -> None:
        db.delete(zone)
        db.commit()

    def has_dependencies(self, db: Session, zone_id: int) -> bool:
        has_driver = db.scalar(
            select(Livreur.id).where(Livreur.id_zone == zone_id).limit(1)
        )
        if has_driver is not None:
            return True
        has_parcel = db.scalar(
            select(Colis.id).where(Colis.id_zone == zone_id).limit(1)
        )
        return has_parcel is not None
