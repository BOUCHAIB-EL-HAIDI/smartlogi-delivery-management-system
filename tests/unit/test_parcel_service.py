from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from app.core.exceptions import (
    DriverZoneMismatchException,
    InvalidStatusTransitionException,
    MissingDeliveryProofException,
    NotFoundException,
)
from app.modules.clients.mapper import to_client_response
from app.modules.clients.models import ClientExpediteur
from app.modules.delivery_history.mapper import to_history_response
from app.modules.delivery_history.models import HistoriqueLivraison
from app.modules.drivers.mapper import to_driver_response
from app.modules.drivers.models import Livreur
from app.modules.parcels.mapper import to_parcel_response, to_parcel_tracking_response
from app.modules.parcels.models import Colis
from app.modules.parcels.schemas import ParcelCreate
from app.modules.parcels.service import ParcelService
from app.modules.recipients.mapper import to_recipient_response
from app.modules.recipients.models import Destinataire
from app.modules.zones.mapper import to_zone_response
from app.modules.zones.models import Zone


def _make_parcel(
    parcel_id: int = 1,
    statut: str = "créé",
    id_zone: int = 1,
    id_livreur: int | None = None,
) -> Colis:
    return Colis(
        id=parcel_id,
        tracking_number="SL-UNIT-001",
        description="Test parcel",
        poids=1.5,
        statut=statut,
        priorite="normale",
        ville_destination="Casablanca",
        id_client_expediteur=1,
        id_destinataire=1,
        id_zone=id_zone,
        id_livreur=id_livreur,
        date_creation=datetime.now(timezone.utc),
    )


def _make_service() -> tuple[ParcelService, MagicMock, MagicMock, MagicMock]:
    repo = MagicMock()
    history_repo = MagicMock()
    driver_repo = MagicMock()
    client_repo = MagicMock()
    recipient_repo = MagicMock()
    zone_repo = MagicMock()

    client_repo.get_by_id.return_value = MagicMock(id=1)
    recipient_repo.get_by_id.return_value = MagicMock(id=1)
    zone_repo.get_by_id.return_value = MagicMock(id=1)
    repo.get_by_tracking_number.return_value = None

    service = ParcelService(
        repository=repo,
        history_repository=history_repo,
        client_repository=client_repo,
        recipient_repository=recipient_repo,
        driver_repository=driver_repo,
        zone_repository=zone_repo,
    )
    return service, repo, history_repo, driver_repo


def test_create_parcel_adds_initial_history_with_mocked_repos() -> None:
    service, repo, history_repo, _ = _make_service()
    db = MagicMock()

    def _assign_id(_db, parcel, commit=False):
        parcel.id = 10
        parcel.date_creation = datetime.now(timezone.utc)
        return parcel

    repo.create.side_effect = _assign_id
    payload = ParcelCreate(
        description="Book",
        poids=0.8,
        priorite="haute",
        ville_destination="Rabat",
        id_client_expediteur=1,
        id_destinataire=1,
        id_zone=1,
        tracking_number="SL-MOCK-10",
    )

    result = service.create_parcel(db, payload)
    assert result.statut == "créé"
    assert result.tracking_number == "SL-MOCK-10"
    history_repo.add_entry.assert_called_once()
    db.commit.assert_called_once()


def test_assign_driver_rejects_zone_mismatch() -> None:
    service, repo, _, driver_repo = _make_service()
    repo.get_by_id.return_value = _make_parcel(id_zone=1)
    driver_repo.get_by_id.return_value = Livreur(
        id=2, nom="A", prenom="B", telephone="0600000000", vehicule="Van", id_zone=99
    )

    with pytest.raises(DriverZoneMismatchException):
        service.assign_driver(MagicMock(), parcel_id=1, driver_id=2)


def test_transition_status_rules_and_proof() -> None:
    service, repo, history_repo, _ = _make_service()
    db = MagicMock()

    repo.get_by_id.return_value = _make_parcel(statut="créé")
    with pytest.raises(InvalidStatusTransitionException):
        service.transition_status(db, parcel_id=1, new_status="en transit")

    repo.get_by_id.return_value = _make_parcel(statut="en transit")
    with pytest.raises(MissingDeliveryProofException):
        service.transition_status(db, parcel_id=1, new_status="livré", preuve_livraison=" ")

    parcel = _make_parcel(statut="en transit")
    repo.get_by_id.return_value = parcel
    res = service.transition_status(
        db, parcel_id=1, new_status="livré", preuve_livraison="sig.png", commentaire="OK"
    )
    assert res.statut == "livré"
    assert res.preuve_livraison == "sig.png"
    history_repo.add_entry.assert_called_once()


def test_get_parcel_not_found_raises() -> None:
    service, repo, _, _ = _make_service()
    repo.get_by_id.return_value = None
    with pytest.raises(NotFoundException):
        service.get_parcel(MagicMock(), parcel_id=999)


def test_entity_mappers() -> None:
    now = datetime.now(timezone.utc)
    client_dto = to_client_response(
        ClientExpediteur(
            id=1,
            nom="Alami",
            prenom="Sara",
            email="sara@example.com",
            telephone="0612345678",
            adresse="Casablanca",
        )
    )
    recipient_dto = to_recipient_response(
        Destinataire(
            id=2,
            nom="Bennani",
            prenom="Youssef",
            email="youssef@example.com",
            telephone="0698765432",
            adresse="Rabat",
        )
    )
    zone_dto = to_zone_response(Zone(id=3, nom="Casa", code_postal="20000"))
    driver_dto = to_driver_response(
        Livreur(
            id=4,
            nom="Tazi",
            prenom="Karim",
            telephone="0655443322",
            vehicule="Moto",
            id_zone=3,
        )
    )
    parcel = _make_parcel()
    parcel.preuve_livraison = None
    history = HistoriqueLivraison(
        id=5, id_colis=1, statut="créé", date_changement=now, commentaire="init"
    )

    assert client_dto.id == 1
    assert recipient_dto.id == 2
    assert zone_dto.code_postal == "20000"
    assert driver_dto.id_zone == 3
    assert to_history_response(history).statut == "créé"
    assert to_parcel_response(parcel).tracking_number == "SL-UNIT-001"
    assert len(to_parcel_tracking_response(parcel, [history]).historique) == 1
