from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DeliveryHistoryResponse(BaseModel):
    """Response schema for a parcel delivery history record."""

    id: int
    id_colis: int
    statut: str
    date_changement: datetime
    commentaire: str | None = None

    model_config = ConfigDict(from_attributes=True)
