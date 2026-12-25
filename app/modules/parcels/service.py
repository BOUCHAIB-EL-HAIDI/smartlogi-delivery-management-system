import math
import uuid

from sqlalchemy import delete as sql_delete
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictException,
    DriverZoneMismatchException,
    DuplicateResourceException,
    ForbiddenException,
    InvalidStatusTransitionException,
    MissingDeliveryProofException,
    NotFoundException,
)
from app.modules.auth.models import Utilisateur
from app.modules.clients.repository import ClientRepository
from app.modules.delivery_history.models import HistoriqueLivraison
from app.modules.delivery_history.repository import DeliveryHistoryRepository
from app.modules.drivers.repository import DriverRepository
from app.modules.parcels.mapper import to_parcel_response, to_parcel_tracking_response
from app.modules.parcels.models import Colis
from app.modules.parcels.repository import ParcelRepository
from app.modules.parcels.schemas import (
    PaginatedParcelResponse,
    ParcelCreate,
    ParcelResponse,
    ParcelTrackingResponse,
    ParcelUpdate,
    PublicParcelStatusResponse,
)
from app.modules.recipients.repository import RecipientRepository
from app.modules.zones.repository import ZoneRepository

ALLOWED_TRANSITIONS: dict[str, str] = {
    "créé": "collecté",
    "collecté": "en stock",
    "en stock": "en transit",
    "en transit": "livré",
}


class ParcelService:
    """Business logic for parcels, lifecycle transitions, assignment, and tracking."""

    def __init__(
        self,
        repository: ParcelRepository | None = None,
        history_repository: DeliveryHistoryRepository | None = None,
        client_repository: ClientRepository | None = None,
        recipient_repository: RecipientRepository | None = None,
        driver_repository: DriverRepository | None = None,
        zone_repository: ZoneRepository | None = None,
    ):
        self.repository = repository or ParcelRepository()
        self.history_repository = history_repository or DeliveryHistoryRepository()
        self.client_repository = client_repository or ClientRepository()
        self.recipient_repository = recipient_repository or RecipientRepository()
        self.driver_repository = driver_repository or DriverRepository()
        self.zone_repository = zone_repository or ZoneRepository()

    def _generate_tracking_number(self) -> str:
        return f"SL-{uuid.uuid4().hex[:10].upper()}"

    def create_parcel(self, db: Session, payload: ParcelCreate) -> ParcelResponse:
        if not self.client_repository.get_by_id(db, payload.id_client_expediteur):
            raise NotFoundException(
                f"Sender client {payload.id_client_expediteur} not found"
            )
        if not self.recipient_repository.get_by_id(db, payload.id_destinataire):
            raise NotFoundException(f"Recipient {payload.id_destinataire} not found")
        if not self.zone_repository.get_by_id(db, payload.id_zone):
            raise NotFoundException(f"Zone {payload.id_zone} not found")

        tracking_number = payload.tracking_number or self._generate_tracking_number()
        if self.repository.get_by_tracking_number(db, tracking_number):
            raise DuplicateResourceException(
                f"Parcel with tracking number '{tracking_number}' already exists"
            )

        parcel = Colis(
            tracking_number=tracking_number,
            description=payload.description,
            poids=payload.poids,
            statut="créé",
            priorite=payload.priorite,
            ville_destination=payload.ville_destination,
            id_client_expediteur=payload.id_client_expediteur,
            id_destinataire=payload.id_destinataire,
            id_zone=payload.id_zone,
        )

        try:
            self.repository.create(db, parcel, commit=False)
            db.flush()
            initial_history = HistoriqueLivraison(
                id_colis=parcel.id,
                statut="créé",
                commentaire="Colis créé",
            )
            self.history_repository.add_entry(db, initial_history, commit=False)
            db.commit()
            db.refresh(parcel)
        except Exception:
            db.rollback()
            raise

        return to_parcel_response(parcel)

    def get_parcel(self, db: Session, parcel_id: int) -> ParcelResponse:
        parcel = self.repository.get_by_id(db, parcel_id)
        if not parcel:
            raise NotFoundException(f"Parcel {parcel_id} not found")
        return to_parcel_response(parcel)

    def update_parcel(
        self, db: Session, parcel_id: int, payload: ParcelUpdate
    ) -> ParcelResponse:
        parcel = self.repository.get_by_id(db, parcel_id)
        if not parcel:
            raise NotFoundException(f"Parcel {parcel_id} not found")

        update_data = payload.model_dump(exclude_unset=True)
        if "id_zone" in update_data:
            if not self.zone_repository.get_by_id(db, update_data["id_zone"]):
                raise NotFoundException(f"Zone {update_data['id_zone']} not found")

        updated = self.repository.update(db, parcel, update_data, commit=True)
        return to_parcel_response(updated)

    def delete_parcel(self, db: Session, parcel_id: int) -> None:
        parcel = self.repository.get_by_id(db, parcel_id)
        if not parcel:
            raise NotFoundException(f"Parcel {parcel_id} not found")
        if parcel.statut != "créé":
            raise ConflictException(
                f"Cannot delete parcel {parcel_id} with status '{parcel.statut}'"
            )
        try:
            db.execute(
                sql_delete(HistoriqueLivraison).where(
                    HistoriqueLivraison.id_colis == parcel_id
                )
            )
            db.delete(parcel)
            db.commit()
        except Exception:
            db.rollback()
            raise

    def assign_driver(
        self, db: Session, parcel_id: int, driver_id: int
    ) -> ParcelResponse:
        parcel = self.repository.get_by_id(db, parcel_id)
        if not parcel:
            raise NotFoundException(f"Parcel {parcel_id} not found")

        driver = self.driver_repository.get_by_id(db, driver_id)
        if not driver:
            raise NotFoundException(f"Driver {driver_id} not found")

        if driver.id_zone != parcel.id_zone:
            raise DriverZoneMismatchException(
                f"Driver {driver_id} belongs to zone {driver.id_zone}, "
                f"but parcel {parcel_id} belongs to zone {parcel.id_zone}"
            )

        updated = self.repository.update(
            db, parcel, {"id_livreur": driver_id}, commit=True
        )
        return to_parcel_response(updated)

    def transition_status(
        self,
        db: Session,
        parcel_id: int,
        new_status: str,
        commentaire: str | None = None,
        preuve_livraison: str | None = None,
    ) -> ParcelResponse:
        parcel = self.repository.get_by_id(db, parcel_id)
        if not parcel:
            raise NotFoundException(f"Parcel {parcel_id} not found")

        expected_next = ALLOWED_TRANSITIONS.get(parcel.statut)
        if expected_next != new_status:
            raise InvalidStatusTransitionException(
                f"Invalid status transition from '{parcel.statut}' to '{new_status}'"
            )

        if new_status == "livré":
            proof = (preuve_livraison or "").strip()
            if not proof:
                raise MissingDeliveryProofException()
            parcel.preuve_livraison = proof

        parcel.statut = new_status

        try:
            history_entry = HistoriqueLivraison(
                id_colis=parcel.id,
                statut=new_status,
                commentaire=commentaire,
            )
            self.history_repository.add_entry(db, history_entry, commit=False)
            db.commit()
            db.refresh(parcel)
        except Exception:
            db.rollback()
            raise

        return to_parcel_response(parcel)

    def track_parcel(
        self, db: Session, tracking_number: str
    ) -> ParcelTrackingResponse:
        parcel = self.repository.get_by_tracking_number(db, tracking_number)
        if not parcel:
            raise NotFoundException(
                f"Parcel with tracking number '{tracking_number}' not found"
            )
        history = self.history_repository.get_by_parcel_id(db, parcel.id)
        return to_parcel_tracking_response(parcel, history)

    def get_public_status(self, db: Session, parcel_id: int) -> PublicParcelStatusResponse:
        parcel = self.repository.get_by_id(db, parcel_id)
        if not parcel:
            raise NotFoundException(f"Parcel {parcel_id} not found")
        history = self.history_repository.get_by_parcel_id(db, parcel.id)
        last_update = history[-1].date_changement if history else parcel.date_creation
        return PublicParcelStatusResponse(
            statut=parcel.statut,
            derniere_mise_a_jour=last_update,
            ville_destination=parcel.ville_destination,
        )

    def ensure_can_access_parcel(
        self, parcel: Colis, current_user: Utilisateur
    ) -> None:
        if current_user.role == "GESTIONNAIRE":
            return
        if (
            current_user.role == "CLIENT_EXPEDITEUR"
            and parcel.id_client_expediteur == current_user.id_client_expediteur
        ):
            return
        if (
            current_user.role == "LIVREUR"
            and parcel.id_livreur == current_user.id_livreur
        ):
            return
        raise ForbiddenException("You do not have access to this parcel")

    def ensure_can_update_parcel_status(
        self, parcel: Colis, current_user: Utilisateur
    ) -> None:
        if current_user.role == "GESTIONNAIRE":
            return
        if (
            current_user.role == "LIVREUR"
            and parcel.id_livreur == current_user.id_livreur
        ):
            return
        raise ForbiddenException("You are not allowed to update this parcel's status")

    def list_parcels(
        self,
        db: Session,
        *,
        statut: str | None = None,
        zone_id: int | None = None,
        ville_destination: str | None = None,
        priorite: str | None = None,
        search: str | None = None,
        sort_by: str = "date_creation",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedParcelResponse:
        items, total_records = self.repository.list_filtered(
            db,
            statut=statut,
            zone_id=zone_id,
            ville_destination=ville_destination,
            priorite=priorite,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        total_pages = math.ceil(total_records / page_size) if total_records > 0 else 0
        return PaginatedParcelResponse(
            items=[to_parcel_response(p) for p in items],
            page=page,
            page_size=page_size,
            total_records=total_records,
            total_pages=total_pages,
        )

    def list_sender_parcels(
        self, db: Session, client_id: int, skip: int = 0, limit: int = 100
    ) -> list[ParcelResponse]:
        if not self.client_repository.get_by_id(db, client_id):
            raise NotFoundException(f"Sender client {client_id} not found")
        parcels = self.repository.get_by_sender_id(db, client_id, skip=skip, limit=limit)
        return [to_parcel_response(p) for p in parcels]

    def list_driver_parcels(
        self, db: Session, driver_id: int, skip: int = 0, limit: int = 100
    ) -> list[ParcelResponse]:
        if not self.driver_repository.get_by_id(db, driver_id):
            raise NotFoundException(f"Driver {driver_id} not found")
        parcels = self.repository.get_by_driver_id(db, driver_id, skip=skip, limit=limit)
        return [to_parcel_response(p) for p in parcels]
