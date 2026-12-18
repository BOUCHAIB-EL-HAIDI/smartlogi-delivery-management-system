from sqlalchemy.orm import Session

from app.modules.clients.models import ClientExpediteur
from app.modules.delivery_history.models import HistoriqueLivraison
from app.modules.drivers.models import Livreur
from app.modules.parcels.models import Colis
from app.modules.recipients.models import Destinataire
from app.modules.zones.models import Zone


def test_model_relationships(db_session: Session) -> None:
    """Verify ORM relationships across all six SmartLogi entities."""
    zone = Zone(nom="Rabat Agdal", code_postal="10090")
    sender = ClientExpediteur(
        nom="Idrisi",
        prenom="Nadia",
        email="nadia@example.com",
        telephone="0600000001",
        adresse="Rabat",
    )
    recipient = Destinataire(
        nom="Chakir",
        prenom="Omar",
        email="omar@example.com",
        telephone="0600000002",
        adresse="Tanger",
    )
    db_session.add_all([zone, sender, recipient])
    db_session.flush()

    driver = Livreur(
        nom="Mansouri",
        prenom="Ali",
        telephone="0600000003",
        vehicule="Moto",
        id_zone=zone.id,
    )
    db_session.add(driver)
    db_session.flush()

    parcel = Colis(
        tracking_number="SL-TEST0001",
        description="Documents importants",
        poids=1.5,
        statut="créé",
        priorite="haute",
        ville_destination="Rabat",
        id_client_expediteur=sender.id,
        id_destinataire=recipient.id,
        id_zone=zone.id,
        id_livreur=driver.id,
    )
    db_session.add(parcel)
    db_session.flush()

    history = HistoriqueLivraison(
        id_colis=parcel.id,
        statut="créé",
        commentaire="Création test",
    )
    db_session.add(history)
    db_session.commit()
    db_session.refresh(parcel)

    assert parcel.client_expediteur.id == sender.id
    assert parcel.destinataire.id == recipient.id
    assert parcel.zone.id == zone.id
    assert parcel.livreur is not None and parcel.livreur.id == driver.id
    assert len(parcel.historique_livraisons) == 1
    assert parcel.historique_livraisons[0].statut == "créé"
    assert len(zone.livreurs) == 1
    assert len(zone.colis) == 1
    assert len(sender.colis) == 1
    assert len(recipient.colis) == 1
