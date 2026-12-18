from sqlalchemy.orm import Session

from app.core.exceptions import ConflictException, NotFoundException
from app.modules.drivers.mapper import to_driver_response
from app.modules.drivers.models import Livreur
from app.modules.drivers.repository import DriverRepository
from app.modules.drivers.schemas import DriverCreate, DriverResponse, DriverUpdate
from app.modules.zones.repository import ZoneRepository


class DriverService:
    """Business logic for managing delivery drivers."""

    def __init__(
        self,
        repository: DriverRepository | None = None,
        zone_repository: ZoneRepository | None = None,
    ):
        self.repository = repository or DriverRepository()
        self.zone_repository = zone_repository or ZoneRepository()

    def create_driver(self, db: Session, payload: DriverCreate) -> DriverResponse:
        if not self.zone_repository.get_by_id(db, payload.id_zone):
            raise NotFoundException(f"Zone {payload.id_zone} not found")
        driver = Livreur(**payload.model_dump())
        created = self.repository.create(db, driver)
        return to_driver_response(created)

    def get_driver(self, db: Session, driver_id: int) -> DriverResponse:
        driver = self.repository.get_by_id(db, driver_id)
        if not driver:
            raise NotFoundException(f"Driver {driver_id} not found")
        return to_driver_response(driver)

    def list_drivers(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        zone_id: int | None = None,
        search: str | None = None,
    ) -> list[DriverResponse]:
        drivers = self.repository.get_all(
            db, skip=skip, limit=limit, zone_id=zone_id, search=search
        )
        return [to_driver_response(d) for d in drivers]

    def update_driver(
        self, db: Session, driver_id: int, payload: DriverUpdate
    ) -> DriverResponse:
        driver = self.repository.get_by_id(db, driver_id)
        if not driver:
            raise NotFoundException(f"Driver {driver_id} not found")

        update_data = payload.model_dump(exclude_unset=True)
        if "id_zone" in update_data:
            if not self.zone_repository.get_by_id(db, update_data["id_zone"]):
                raise NotFoundException(f"Zone {update_data['id_zone']} not found")

        updated = self.repository.update(db, driver, update_data)
        return to_driver_response(updated)

    def delete_driver(self, db: Session, driver_id: int) -> None:
        driver = self.repository.get_by_id(db, driver_id)
        if not driver:
            raise NotFoundException(f"Driver {driver_id} not found")
        if self.repository.has_parcels(db, driver_id):
            raise ConflictException(
                f"Cannot delete driver {driver_id} because they have assigned parcels"
            )
        self.repository.delete(db, driver)
