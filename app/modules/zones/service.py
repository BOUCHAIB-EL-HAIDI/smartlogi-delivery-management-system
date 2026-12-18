from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, DuplicateResourceException, NotFoundException
from app.modules.zones.mapper import to_zone_response
from app.modules.zones.models import Zone
from app.modules.zones.repository import ZoneRepository
from app.modules.zones.schemas import ZoneCreate, ZoneResponse, ZoneUpdate


class ZoneService:
    """Business logic for managing delivery zones."""

    def __init__(self, repository: ZoneRepository | None = None):
        self.repository = repository or ZoneRepository()

    def create_zone(self, db: Session, payload: ZoneCreate) -> ZoneResponse:
        if self.repository.get_by_postal_code(db, payload.code_postal):
            raise DuplicateResourceException(
                f"Zone with postal code '{payload.code_postal}' already exists"
            )
        zone = Zone(**payload.model_dump())
        created = self.repository.create(db, zone)
        return to_zone_response(created)

    def get_zone(self, db: Session, zone_id: int) -> ZoneResponse:
        zone = self.repository.get_by_id(db, zone_id)
        if not zone:
            raise NotFoundException(f"Zone {zone_id} not found")
        return to_zone_response(zone)

    def list_zones(
        self, db: Session, skip: int = 0, limit: int = 100
    ) -> list[ZoneResponse]:
        zones = self.repository.get_all(db, skip=skip, limit=limit)
        return [to_zone_response(z) for z in zones]

    def update_zone(
        self, db: Session, zone_id: int, payload: ZoneUpdate
    ) -> ZoneResponse:
        zone = self.repository.get_by_id(db, zone_id)
        if not zone:
            raise NotFoundException(f"Zone {zone_id} not found")

        update_data = payload.model_dump(exclude_unset=True)
        if "code_postal" in update_data and update_data["code_postal"] != zone.code_postal:
            if self.repository.get_by_postal_code(db, update_data["code_postal"]):
                raise DuplicateResourceException(
                    f"Zone with postal code '{update_data['code_postal']}' already exists"
                )

        updated = self.repository.update(db, zone, update_data)
        return to_zone_response(updated)

    def delete_zone(self, db: Session, zone_id: int) -> None:
        zone = self.repository.get_by_id(db, zone_id)
        if not zone:
            raise NotFoundException(f"Zone {zone_id} not found")
        if self.repository.has_dependencies(db, zone_id):
            raise ConflictException(
                f"Cannot delete zone {zone_id} because it has associated drivers or parcels"
            )
        self.repository.delete(db, zone)
