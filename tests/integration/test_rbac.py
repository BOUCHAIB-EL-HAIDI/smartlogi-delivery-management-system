from fastapi.testclient import TestClient

from app.core.security import create_access_token, hash_password
from app.modules.auth.models import Utilisateur


def _auth_header(user: Utilisateur) -> dict[str, str]:
    token = create_access_token(subject=str(user.id), role=user.role)
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_requests_return_401(anon_client: TestClient) -> None:
    assert anon_client.get("/clients/").status_code == 401
    assert anon_client.get("/recipients/").status_code == 401
    assert anon_client.get("/zones/").status_code == 401
    assert anon_client.get("/drivers/").status_code == 401
    assert anon_client.get("/parcels/").status_code == 401
    assert anon_client.get("/delivery-history/").status_code == 401
    assert anon_client.get("/auth/me").status_code == 401


def test_public_parcel_status_endpoint_needs_no_auth(
    client: TestClient, anon_client: TestClient, sample_entities: dict
) -> None:
    parcel = client.post(
        "/parcels/",
        json={
            "description": "Public tracking test",
            "poids": 1.0,
            "priorite": "normale",
            "ville_destination": "Tanger",
            "id_client_expediteur": sample_entities["sender"]["id"],
            "id_destinataire": sample_entities["recipient"]["id"],
            "id_zone": sample_entities["zone"]["id"],
        },
    ).json()

    res = anon_client.get(f"/public/colis/{parcel['id']}/statut")
    assert res.status_code == 200
    body = res.json()
    assert set(body.keys()) == {"statut", "derniere_mise_a_jour", "ville_destination"}
    assert body["statut"] == "créé"
    assert body["ville_destination"] == "Tanger"

    assert anon_client.get("/public/colis/999999/statut").status_code == 404


def test_rbac_and_data_isolation(
    client: TestClient, anon_client: TestClient, db_session, sample_entities: dict
) -> None:
    # Second sender & driver
    other_sender = client.post(
        "/clients/",
        json={
            "nom": "Other",
            "prenom": "Sender",
            "email": "other.sender@example.com",
            "telephone": "0600000001",
            "adresse": "Fes",
        },
    ).json()
    other_driver = client.post(
        "/drivers/",
        json={
            "nom": "Other",
            "prenom": "Driver",
            "telephone": "0600000002",
            "vehicule": "Bike",
            "id_zone": sample_entities["zone"]["id"],
        },
    ).json()

    client_user = Utilisateur(
        email="client.user@example.com",
        mot_de_passe_hash=hash_password("ClientPass123!"),
        role="CLIENT_EXPEDITEUR",
        actif=True,
        id_client_expediteur=sample_entities["sender"]["id"],
    )
    driver_user = Utilisateur(
        email="driver.user@example.com",
        mot_de_passe_hash=hash_password("DriverPass123!"),
        role="LIVREUR",
        actif=True,
        id_livreur=sample_entities["driver"]["id"],
    )
    db_session.add_all([client_user, driver_user])
    db_session.commit()

    # Manager creates a parcel owned by sender 1 and assigned to driver 1, and another parcel for sender 2
    p1 = client.post(
        "/parcels/",
        json={
            "description": "P1",
            "poids": 1.0,
            "priorite": "normale",
            "ville_destination": "Casa",
            "id_client_expediteur": sample_entities["sender"]["id"],
            "id_destinataire": sample_entities["recipient"]["id"],
            "id_zone": sample_entities["zone"]["id"],
        },
    ).json()
    client.patch(
        f"/parcels/{p1['id']}/assign-driver",
        json={"id_livreur": sample_entities["driver"]["id"]},
    )
    p2 = client.post(
        "/parcels/",
        json={
            "description": "P2",
            "poids": 2.0,
            "priorite": "basse",
            "ville_destination": "Rabat",
            "id_client_expediteur": other_sender["id"],
            "id_destinataire": sample_entities["recipient"]["id"],
            "id_zone": sample_entities["zone"]["id"],
        },
    ).json()

    c_hdr = _auth_header(client_user)
    d_hdr = _auth_header(driver_user)

    # CLIENT_EXPEDITEUR cannot access admin routes or other sender's parcels
    assert anon_client.get("/clients/", headers=c_hdr).status_code == 403
    assert anon_client.get("/parcels/", headers=c_hdr).status_code == 403
    assert anon_client.get(f"/parcels/{p1['id']}", headers=c_hdr).status_code == 200
    assert anon_client.get(f"/parcels/{p2['id']}", headers=c_hdr).status_code == 403
    assert anon_client.get(f"/parcels/sender/{other_sender['id']}", headers=c_hdr).status_code == 403
    assert anon_client.patch(f"/parcels/{p1['id']}/collect", headers=c_hdr).status_code == 403

    # CLIENT_EXPEDITEUR cannot create a parcel for another client
    forged = anon_client.post(
        "/parcels/",
        headers=c_hdr,
        json={
            "description": "Forged",
            "poids": 1.0,
            "priorite": "normale",
            "ville_destination": "Casa",
            "id_client_expediteur": other_sender["id"],
            "id_destinataire": sample_entities["recipient"]["id"],
            "id_zone": sample_entities["zone"]["id"],
        },
    )
    assert forged.status_code == 403

    # LIVREUR can access & update assigned parcel p1, but not unassigned p2 or other driver's list
    assert anon_client.get(f"/parcels/{p1['id']}", headers=d_hdr).status_code == 200
    assert anon_client.get(f"/parcels/{p2['id']}", headers=d_hdr).status_code == 403
    assert anon_client.get(f"/parcels/driver/{other_driver['id']}", headers=d_hdr).status_code == 403
    assert anon_client.patch(f"/parcels/{p1['id']}/collect", headers=d_hdr).status_code == 200
    assert anon_client.patch(f"/parcels/{p2['id']}/collect", headers=d_hdr).status_code == 403
    assert anon_client.get(f"/delivery-history/parcel/{p1['id']}", headers=d_hdr).status_code == 200
    assert anon_client.get(f"/delivery-history/parcel/{p2['id']}", headers=d_hdr).status_code == 403
