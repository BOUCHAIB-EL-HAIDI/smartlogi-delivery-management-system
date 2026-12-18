from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.parcels.models import Colis
    from app.modules.zones.models import Zone


class Livreur(Base):
    """Delivery driver assigned to a zone and parcels."""

    __tablename__ = "livreurs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    prenom: Mapped[str] = mapped_column(String(100), nullable=False)
    telephone: Mapped[str] = mapped_column(String(30), nullable=False)
    vehicule: Mapped[str] = mapped_column(String(100), nullable=False)
    id_zone: Mapped[int] = mapped_column(ForeignKey("zones.id"), nullable=False)

    zone: Mapped[Zone] = relationship(
        "Zone",
        back_populates="livreurs",
    )
    colis: Mapped[list[Colis]] = relationship(
        "Colis",
        back_populates="livreur",
    )
