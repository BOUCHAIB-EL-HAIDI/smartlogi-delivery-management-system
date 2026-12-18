from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.clients.models import ClientExpediteur
    from app.modules.delivery_history.models import HistoriqueLivraison
    from app.modules.drivers.models import Livreur
    from app.modules.recipients.models import Destinataire
    from app.modules.zones.models import Zone


class Colis(Base):
    """Parcel tracked through the delivery system."""

    __tablename__ = "colis"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    tracking_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    poids: Mapped[float] = mapped_column(Float, nullable=False)
    statut: Mapped[str] = mapped_column(String(50), nullable=False, default="créé")
    priorite: Mapped[str] = mapped_column(String(50), nullable=False, default="normale")
    ville_destination: Mapped[str] = mapped_column(String(100), nullable=False)
    preuve_livraison: Mapped[str | None] = mapped_column(Text, nullable=True)

    id_livreur: Mapped[int | None] = mapped_column(ForeignKey("livreurs.id"), nullable=True)
    id_client_expediteur: Mapped[int] = mapped_column(
        ForeignKey("clients_expediteurs.id"),
        nullable=False,
    )
    id_destinataire: Mapped[int] = mapped_column(
        ForeignKey("destinataires.id"),
        nullable=False,
    )
    id_zone: Mapped[int] = mapped_column(ForeignKey("zones.id"), nullable=False)

    date_creation: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    livreur: Mapped[Livreur | None] = relationship(
        "Livreur",
        back_populates="colis",
    )
    client_expediteur: Mapped[ClientExpediteur] = relationship(
        "ClientExpediteur",
        back_populates="colis",
    )
    destinataire: Mapped[Destinataire] = relationship(
        "Destinataire",
        back_populates="colis",
    )
    zone: Mapped[Zone] = relationship(
        "Zone",
        back_populates="colis",
    )
    historique_livraisons: Mapped[list[HistoriqueLivraison]] = relationship(
        "HistoriqueLivraison",
        back_populates="colis",
        order_by="HistoriqueLivraison.date_changement",
    )
