from fastapi.testclient import TestClient


def test_health_and_swagger_available(client: TestClient) -> None:
    assert client.get("/").status_code == 200
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_client_crud_and_duplicate_email(client: TestClient) -> None:
    payload = {
        "nom": "Fassi",
        "prenom": "Amine",
        "email": "amine.fassi@example.com",
        "telephone": "0611223344",
        "adresse": "Casablanca",
    }
    res = client.post("/clients/", json=payload)
    assert res.status_code == 201
    client_id = res.json()["id"]

    # Duplicate email rejected
    dup = client.post("/clients/", json=payload)
    assert dup.status_code == 409

    # Get & list
    assert client.get(f"/clients/{client_id}").status_code == 200
    assert len(client.get("/clients/").json()) == 1

    # Update
    upd = client.put(f"/clients/{client_id}", json={"ville": "ignored", "nom": "Fassi-Updated"})
    assert upd.status_code == 200
    assert upd.json()["nom"] == "Fassi-Updated"

    # Delete
    assert client.delete(f"/clients/{client_id}").status_code == 204
    assert client.get(f"/clients/{client_id}").status_code == 404


def test_recipient_crud(client: TestClient) -> None:
    res = client.post(
        "/recipients/",
        json={
            "nom": "Berrada",
            "prenom": "Salma",
            "email": "salma@example.com",
            "telephone": "0622334455",
            "adresse": "Marrakech",
        },
    )
    assert res.status_code == 201
    rid = res.json()["id"]

    assert client.get(f"/recipients/{rid}").status_code == 200
    assert client.put(f"/recipients/{rid}", json={"adresse": "Agadir"}).json()["adresse"] == "Agadir"
    assert client.delete(f"/recipients/{rid}").status_code == 204


def test_zone_and_driver_crud_and_search(client: TestClient) -> None:
    zone = client.post("/zones/", json={"nom": "Tanger Port", "code_postal": "90000"})
    assert zone.status_code == 201
    zid = zone.json()["id"]

    # Duplicate postal code rejected
    assert client.post("/zones/", json={"nom": "Dup", "code_postal": "90000"}).status_code == 409

    driver = client.post(
        "/drivers/",
        json={
            "nom": "Ouazzani",
            "prenom": "Rachid",
            "telephone": "0633445566",
            "vehicule": "Fourgon",
            "id_zone": zid,
        },
    )
    assert driver.status_code == 201
    did = driver.json()["id"]

    # Search driver
    search_res = client.get("/drivers/", params={"search": "Ouazzani", "zone_id": zid})
    assert search_res.status_code == 200
    assert len(search_res.json()) == 1

    # Get & update zone and driver
    assert client.get(f"/zones/{zid}").status_code == 200
    assert client.put(f"/zones/{zid}", json={"nom": "Tanger Med"}).json()["nom"] == "Tanger Med"
    assert client.get(f"/drivers/{did}").status_code == 200
    assert client.put(f"/drivers/{did}", json={"vehicule": "Camion"}).json()["vehicule"] == "Camion"

    # Cannot delete zone while driver is attached
    assert client.delete(f"/zones/{zid}").status_code == 409

    # Delete driver then zone
    assert client.delete(f"/drivers/{did}").status_code == 204
    assert client.delete(f"/zones/{zid}").status_code == 204


def test_cannot_delete_entities_with_parcels(
    client: TestClient, sample_entities: dict
) -> None:
    parcel_res = client.post(
        "/parcels/",
        json={
            "description": "Laptop",
            "poids": 2.3,
            "priorite": "haute",
            "ville_destination": "Casablanca",
            "id_client_expediteur": sample_entities["sender"]["id"],
            "id_destinataire": sample_entities["recipient"]["id"],
            "id_zone": sample_entities["zone"]["id"],
        },
    )
    assert parcel_res.status_code == 201

    assert client.delete(f"/clients/{sample_entities['sender']['id']}").status_code == 409
    assert client.delete(f"/recipients/{sample_entities['recipient']['id']}").status_code == 409
    assert client.delete(f"/zones/{sample_entities['zone']['id']}").status_code == 409
