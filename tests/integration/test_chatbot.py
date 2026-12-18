from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from fastapi.testclient import TestClient

from app.core.config import settings


def test_chatbot_missing_url_returns_503(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "CHATBOT_API_URL", "")
    res = client.post("/chatbot/ask", json={"message": "Où est mon colis ?"})
    assert res.status_code == 503
    assert "CHATBOT_API_URL" in res.json()["detail"]


def test_chatbot_success_with_tracking_context(
    client: TestClient, sample_entities: dict, monkeypatch
) -> None:
    parcel = client.post(
        "/parcels/",
        json={
            "description": "Téléphone",
            "poids": 0.5,
            "priorite": "normale",
            "ville_destination": "Tanger",
            "id_client_expediteur": sample_entities["sender"]["id"],
            "id_destinataire": sample_entities["recipient"]["id"],
            "id_zone": sample_entities["zone"]["id"],
            "tracking_number": "SL-CHAT-001",
        },
    ).json()
    assert parcel["tracking_number"] == "SL-CHAT-001"

    monkeypatch.setattr(settings, "CHATBOT_API_URL", "https://llm.example.com/chat")
    monkeypatch.setattr(settings, "CHATBOT_API_KEY", "test-key")

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {"reply": "Votre colis est actuellement créé."}

    mock_async_client = AsyncMock()
    mock_async_client.__aenter__.return_value.post = AsyncMock(
        return_value=mock_response
    )

    with patch("app.modules.chatbot.service.httpx.AsyncClient", return_value=mock_async_client):
        res = client.post(
            "/chatbot/ask",
            json={
                "message": "Quel est le statut de mon colis ?",
                "tracking_number": "SL-CHAT-001",
            },
        )

    assert res.status_code == 200
    body = res.json()
    assert body["reply"] == "Votre colis est actuellement créé."
    assert body["tracking_info"]["tracking_number"] == "SL-CHAT-001"


def test_chatbot_timeout_and_connection_errors(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "CHATBOT_API_URL", "https://llm.example.com/chat")

    mock_timeout_client = AsyncMock()
    mock_timeout_client.__aenter__.return_value.post = AsyncMock(
        side_effect=httpx.ReadTimeout("Timeout")
    )
    with patch("app.modules.chatbot.service.httpx.AsyncClient", return_value=mock_timeout_client):
        res_timeout = client.post("/chatbot/ask", json={"message": "Bonjour"})
    assert res_timeout.status_code == 504

    mock_conn_client = AsyncMock()
    mock_conn_client.__aenter__.return_value.post = AsyncMock(
        side_effect=httpx.ConnectError("Connection failed")
    )
    with patch("app.modules.chatbot.service.httpx.AsyncClient", return_value=mock_conn_client):
        res_conn = client.post("/chatbot/ask", json={"message": "Bonjour"})
    assert res_conn.status_code == 503
