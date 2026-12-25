from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.delivery_history.schemas import DeliveryHistoryResponse

ParcelStatus = Literal["créé", "collecté", "en stock", "en transit", "livré"]
ParcelPriority = Literal["basse", "normale", "haute", "urgente"]


class ParcelCreate(BaseModel):
    """Payload to create a parcel."""

    description: str = Field(..., min_length=1)
    poids: float = Field(..., gt=0)
    priorite: ParcelPriority = "normale"
    ville_destination: str = Field(..., min_length=1, max_length=100)
    id_client_expediteur: int = Field(..., gt=0)
    id_destinataire: int = Field(..., gt=0)
    id_zone: int = Field(..., gt=0)
    tracking_number: str | None = Field(default=None, min_length=3, max_length=50)


class ParcelUpdate(BaseModel):
    """Payload to update editable parcel details."""

    description: str | None = Field(default=None, min_length=1)
    poids: float | None = Field(default=None, gt=0)
    priorite: ParcelPriority | None = None
    ville_destination: str | None = Field(default=None, min_length=1, max_length=100)
    id_zone: int | None = Field(default=None, gt=0)


class ParcelAssignDriver(BaseModel):
    """Payload to assign a driver to a parcel."""

    id_livreur: int = Field(..., gt=0)


class ParcelStatusUpdate(BaseModel):
    """Payload to transition a parcel status."""

    statut: ParcelStatus
    commentaire: str | None = None
    preuve_livraison: str | None = None


class ParcelStatusAction(BaseModel):
    """Optional commentary for dedicated lifecycle transition endpoints."""

    commentaire: str | None = None


class ParcelDeliverRequest(BaseModel):
    """Payload to mark a parcel as delivered with mandatory proof."""

    preuve_livraison: str = Field(..., min_length=1)
    commentaire: str | None = None


class ParcelResponse(BaseModel):
    """Full response schema for a parcel."""

    id: int
    tracking_number: str
    description: str
    poids: float
    statut: str
    priorite: str
    ville_destination: str
    preuve_livraison: str | None = None
    id_livreur: int | None = None
    id_client_expediteur: int
    id_destinataire: int
    id_zone: int
    date_creation: datetime

    model_config = ConfigDict(from_attributes=True)


class ParcelTrackingResponse(BaseModel):
    """Public tracking response exposing only tracking-relevant fields."""

    tracking_number: str
    statut: str
    priorite: str
    ville_destination: str
    date_creation: datetime
    historique: list[DeliveryHistoryResponse]


class PublicParcelStatusResponse(BaseModel):
    """Minimal public parcel status returned without authentication."""

    statut: str
    derniere_mise_a_jour: datetime
    ville_destination: str


class PaginatedParcelResponse(BaseModel):
    """Paginated list of parcels."""

    items: list[ParcelResponse]
    page: int
    page_size: int
    total_records: int
    total_pages: int
