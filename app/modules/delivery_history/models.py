from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.modules.parcels.models import Colis


class HistoriqueLivraison(Base):
    """Status change history record for a parcel."""

    __tablename__ = "historique_livraisons"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    id_colis: Mapped[int] = mapped_column(ForeignKey("colis.id"), nullable=False)
    statut: Mapped[str] = mapped_column(String(50), nullable=False)
    date_changement: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    commentaire: Mapped[str | None] = mapped_column(Text, nullable=True)

    colis: Mapped[Colis] = relationship(
        "Colis",
        back_populates="historique_livraisons",
    )
