from fastapi.testclient import TestClient


def _create_parcel(client: TestClient, entities: dict, **overrides) -> dict:
    payload = {
        "description": "Colis standard",
        "poids": 3.5,
        "priorite": "normale",
        "ville_destination": "Casablanca",
        "id_client_expediteur": entities["sender"]["id"],
        "id_destinataire": entities["recipient"]["id"],
        "id_zone": entities["zone"]["id"],
    }
    payload.update(overrides)
    res = client.post("/parcels/", json=payload)
    assert res.status_code == 201, res.text
    return res.json()


def test_parcel_creation_creates_initial_history(
    client: TestClient, sample_entities: dict
) -> None:
    parcel = _create_parcel(client, sample_entities)
    assert parcel["statut"] == "créé"
    assert parcel["tracking_number"].startswith("SL-")

    history_res = client.get(f"/delivery-history/parcel/{parcel['id']}")
    assert history_res.status_code == 200
    history = res_city = client.get(f"/delivery-history/parcel/{parcel['id']}").json()
    assert len(history) == 1
    assert history[0]["statut"] == "créé"

    # Update and delete parcel while still in 'créé' status
    upd = client.put(f"/parcels/{parcel['id']}", json={"description": "Updated desc"})
    assert upd.status_code == 200
    assert upd.json()["description"] == "Updated desc"
    assert client.delete(f"/parcels/{parcel['id']}").status_code == 204
    assert client.get(f"/parcels/{parcel['id']}").status_code == 404


def test_parcel_lifecycle_and_delivery_proof_requirement(
    client: TestClient, sample_entities: dict
) -> None:
    parcel = _create_parcel(client, sample_entities)
    pid = parcel["id"]

    # Invalid jump from créé -> en transit
    bad_jump = client.patch(
        f"/parcels/{pid}/status",
        json={"statut": "en transit", "commentaire": "Jump"},
    )
    assert bad_jump.status_code == 422

    # Valid sequence: créé -> collecté -> en stock -> en transit
    assert client.patch(f"/parcels/{pid}/collect").json()["statut"] == "collecté"
    assert client.patch(f"/parcels/{pid}/in-stock").json()["statut"] == "en stock"
    assert client.patch(f"/parcels/{pid}/in-transit").json()["statut"] == "en transit"

    # Attempt delivery without proof via /status
    no_proof = client.patch(
        f"/parcels/{pid}/status",
        json={"statut": "livré", "preuve_livraison": "   "},
    )
    assert no_proof.status_code == 422

    # Valid delivery with proof
    delivered = client.patch(
        f"/parcels/{pid}/deliver",
        json={
            "preuve_livraison": "https://cdn.smartlogi.ma/proofs/sig-123.png",
            "commentaire": "Remis au destinataire",
        },
    )
    assert delivered.status_code == 200
    assert delivered.json()["statut"] == "livré"
    assert delivered.json()["preuve_livraison"] == "https://cdn.smartlogi.ma/proofs/sig-123.png"

    # History preserves all 5 steps chronologically
    history = client.get(f"/delivery-history/parcel/{pid}").json()
    assert [h["statut"] for h in history] == [
        "créé",
        "collecté",
        "en stock",
        "en transit",
        "livré",
    ]


def test_driver_assignment_zone_validation(
    client: TestClient, sample_entities: dict
) -> None:
    parcel = _create_parcel(client, sample_entities)
    pid = parcel["id"]

    # Same zone succeeds
    ok = client.patch(
        f"/parcels/{pid}/assign-driver",
        json={"id_livreur": sample_entities["driver"]["id"]},
    )
    assert ok.status_code == 200
    assert ok.json()["id_livreur"] == sample_entities["driver"]["id"]

    # Driver in different zone rejected
    other_zone = client.post(
        "/zones/", json={"nom": "Marrakech Guéliz", "code_postal": "40000"}
    ).json()
    other_driver = client.post(
        "/drivers/",
        json={
            "nom": "Kabbaj",
            "prenom": "Hicham",
            "telephone": "0644556677",
            "vehicule": "Camion",
            "id_zone": other_zone["id"],
        },
    ).json()

    mismatch = client.patch(
        f"/parcels/{pid}/assign-driver",
        json={"id_livreur": other_driver["id"]},
    )
    assert mismatch.status_code == 422


def test_public_tracking_and_sender_driver_listings(
    client: TestClient, sample_entities: dict
) -> None:
    parcel = _create_parcel(
        client, sample_entities, tracking_number="SL-TRACK-999"
    )
    client.patch(
        f"/parcels/{parcel['id']}/assign-driver",
        json={"id_livreur": sample_entities["driver"]["id"]},
    )
    client.patch(f"/parcels/{parcel['id']}/collect")

    track = client.get("/parcels/track/SL-TRACK-999")
    assert track.status_code == 200
    data = track.json()
    assert data["tracking_number"] == "SL-TRACK-999"
    assert data["statut"] == "collecté"
    assert "id_client_expediteur" not in data
    assert len(data["historique"]) == 2

    sender_parcels = client.get(
        f"/parcels/sender/{sample_entities['sender']['id']}"
    )
    assert sender_parcels.status_code == 200
    assert len(sender_parcels.json()) == 1

    driver_parcels = client.get(
        f"/parcels/driver/{sample_entities['driver']['id']}"
    )
    assert driver_parcels.status_code == 200
    assert len(driver_parcels.json()) == 1


def test_parcel_filtering_search_sorting_and_pagination(
    client: TestClient, sample_entities: dict
) -> None:
    p1 = _create_parcel(
        client,
        sample_entities,
        description="Ordinateur portable",
        priorite="urgente",
        ville_destination="Rabat",
        tracking_number="SL-FIND-001",
    )
    p2 = _create_parcel(
        client,
        sample_entities,
        description="Livres scolaires",
        priorite="basse",
        ville_destination="Fes",
        tracking_number="SL-FIND-002",
    )
    _create_parcel(
        client,
        sample_entities,
        description="Vêtements",
        priorite="normale",
        ville_destination="Rabat",
        tracking_number="SL-FIND-003",
    )
    client.patch(f"/parcels/{p2['id']}/collect")

    # Filter by status
    res_status = client.get("/parcels/", params={"statut": "collecté"})
    assert res_status.status_code == 200
    assert res_status.json()["total_records"] == 1
    assert res_status.json()["items"][0]["id"] == p2["id"]

    # Filter by destination city & priority
    res_city = client.get(
        "/parcels/", params={"ville_destination": "Rabat", "priorite": "urgente"}
    )
    assert res_city.json()["total_records"] == 1
    assert res_city.json()["items"][0]["id"] == p1["id"]

    # Search by tracking number & sender name
    assert client.get("/parcels/", params={"search": "SL-FIND-002"}).json()["total_records"] == 1
    assert client.get("/parcels/", params={"search": "Alami"}).json()["total_records"] == 3

    # Sorting & Pagination
    page1 = client.get(
        "/parcels/",
        params={"sort_by": "priorite", "sort_order": "asc", "page": 1, "page_size": 2},
    )
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total_records"] == 3
    assert body1["total_pages"] == 2
    assert len(body1["items"]) == 2
    assert body1["items"][0]["priorite"] == "basse"
