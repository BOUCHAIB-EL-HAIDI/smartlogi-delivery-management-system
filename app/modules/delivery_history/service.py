from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException
from app.modules.delivery_history.mapper import to_history_response
from app.modules.delivery_history.repository import DeliveryHistoryRepository
from app.modules.delivery_history.schemas import DeliveryHistoryResponse
from app.modules.parcels.models import Colis


class DeliveryHistoryService:
    """Business logic for consulting parcel delivery history."""

    def __init__(self, repository: DeliveryHistoryRepository | None = None):
        self.repository = repository or DeliveryHistoryRepository()

    def get_parcel_history(
        self, db: Session, parcel_id: int
    ) -> list[DeliveryHistoryResponse]:
        parcel = db.get(Colis, parcel_id)
        if not parcel:
            raise NotFoundException(f"Parcel {parcel_id} not found")
        entries = self.repository.get_by_parcel_id(db, parcel_id)
        return [to_history_response(entry) for entry in entries]

    def list_all_history(
        self, db: Session, skip: int = 0, limit: int = 100
    ) -> list[DeliveryHistoryResponse]:
        entries = self.repository.get_all(db, skip=skip, limit=limit)
        return [to_history_response(entry) for entry in entries]
