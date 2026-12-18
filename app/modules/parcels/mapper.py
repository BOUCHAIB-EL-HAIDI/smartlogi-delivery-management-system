from app.modules.delivery_history.mapper import to_history_response
from app.modules.delivery_history.models import HistoriqueLivraison
from app.modules.parcels.models import Colis
from app.modules.parcels.schemas import ParcelResponse, ParcelTrackingResponse


def to_parcel_response(parcel: Colis) -> ParcelResponse:
    """Convert a Colis ORM model into a ParcelResponse schema."""
    return ParcelResponse.model_validate(parcel)


def to_parcel_tracking_response(
    parcel: Colis, history: list[HistoriqueLivraison]
) -> ParcelTrackingResponse:
    """Convert a Colis ORM model and its history into a public tracking response."""
    return ParcelTrackingResponse(
        tracking_number=parcel.tracking_number,
        statut=parcel.statut,
        priorite=parcel.priorite,
        ville_destination=parcel.ville_destination,
        date_creation=parcel.date_creation,
        historique=[to_history_response(entry) for entry in history],
    )
