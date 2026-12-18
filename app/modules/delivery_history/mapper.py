from app.modules.delivery_history.models import HistoriqueLivraison
from app.modules.delivery_history.schemas import DeliveryHistoryResponse


def to_history_response(entry: HistoriqueLivraison) -> DeliveryHistoryResponse:
    """Convert a HistoriqueLivraison ORM model into a DeliveryHistoryResponse schema."""
    return DeliveryHistoryResponse.model_validate(entry)
