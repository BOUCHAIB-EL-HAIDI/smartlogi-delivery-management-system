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


def test_chatbot_openai_compatible_chat_completions(
    client: TestClient, sample_entities: dict, monkeypatch
) -> None:
    client.post(
        "/parcels/",
        json={
            "description": "Ordinateur portable",
            "poids": 2.1,
            "priorite": "haute",
            "ville_destination": "Casablanca",
            "id_client_expediteur": sample_entities["sender"]["id"],
            "id_destinataire": sample_entities["recipient"]["id"],
            "id_zone": sample_entities["zone"]["id"],
            "tracking_number": "SL-VLLM-001",
        },
    )

    monkeypatch.setattr(
        settings, "CHATBOT_API_URL", "http://localhost:8001/v1/chat/completions"
    )
    monkeypatch.setattr(settings, "CHATBOT_MODEL", "customer-support")
    monkeypatch.setattr(settings, "CHATBOT_API_KEY", "")

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Your parcel SL-VLLM-001 is currently created.",
                }
            }
        ]
    }

    mock_post = AsyncMock(return_value=mock_response)
    mock_async_client = AsyncMock()
    mock_async_client.__aenter__.return_value.post = mock_post

    with patch("app.modules.chatbot.service.httpx.AsyncClient", return_value=mock_async_client):
        res = client.post(
            "/chatbot/ask",
            json={
                "message": "Where is my parcel?",
                "tracking_number": "SL-VLLM-001",
            },
        )

    assert res.status_code == 200
    body = res.json()
    assert body["reply"] == "Your parcel SL-VLLM-001 is currently created."
    assert body["tracking_info"]["tracking_number"] == "SL-VLLM-001"

    sent_payload = mock_post.call_args.kwargs["json"]
    assert sent_payload["model"] == "customer-support"
    assert sent_payload["messages"][0]["role"] == "system"
    assert "SL-VLLM-001" in sent_payload["messages"][0]["content"]
    assert "Casablanca" in sent_payload["messages"][0]["content"]
    assert sent_payload["messages"][1] == {
        "role": "user",
        "content": "Where is my parcel?",
    }


def test_chatbot_bad_gateway_on_invalid_json_or_http_error(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        settings, "CHATBOT_API_URL", "http://localhost:8001/v1/chat/completions"
    )

    mock_bad_json_resp = MagicMock()
    mock_bad_json_resp.raise_for_status = MagicMock()
    mock_bad_json_resp.json.side_effect = ValueError("Invalid JSON")

    mock_client_json = AsyncMock()
    mock_client_json.__aenter__.return_value.post = AsyncMock(
        return_value=mock_bad_json_resp
    )
    with patch("app.modules.chatbot.service.httpx.AsyncClient", return_value=mock_client_json):
        res_json = client.post("/chatbot/ask", json={"message": "Hello"})
    assert res_json.status_code == 502

    req = httpx.Request("POST", "http://localhost:8001/v1/chat/completions")
    resp = httpx.Response(500, request=req)
    mock_http_err_resp = MagicMock()
    mock_http_err_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
        "Server error", request=req, response=resp
    )

    mock_client_http = AsyncMock()
    mock_client_http.__aenter__.return_value.post = AsyncMock(
        return_value=mock_http_err_resp
    )
    with patch("app.modules.chatbot.service.httpx.AsyncClient", return_value=mock_client_http):
        res_http = client.post("/chatbot/ask", json={"message": "Hello"})
    assert res_http.status_code == 502
