from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.drivers.models import Livreur
    from app.modules.parcels.models import Colis


class Zone(Base):
    """Geographical delivery zone."""

    __tablename__ = "zones"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    code_postal: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)

    livreurs: Mapped[list[Livreur]] = relationship(
        "Livreur",
        back_populates="zone",
    )
    colis: Mapped[list[Colis]] = relationship(
        "Colis",
        back_populates="zone",
    )
