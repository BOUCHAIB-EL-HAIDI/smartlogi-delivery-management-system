import logging

import httpx
from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ChatbotServiceException
from app.modules.chatbot.schemas import ChatRequest, ChatResponse
from app.modules.parcels.schemas import ParcelTrackingResponse
from app.modules.parcels.service import ParcelService

logger = logging.getLogger("smartlogi.chatbot")


class ChatbotService:
    """Service that forwards customer support questions to an external LLM REST API."""

    def __init__(self, parcel_service: ParcelService | None = None):
        self.parcel_service = parcel_service or ParcelService()

    def _extract_reply(self, data: dict) -> str:
        for key in ("reply", "answer", "response", "message"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            message = choices[0].get("message", {})
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()

        raise ChatbotServiceException(
            "Invalid response format received from chatbot API",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )

    def _is_openai_compatible(self, api_url: str) -> bool:
        return api_url.rstrip("/").endswith("/chat/completions")

    def _build_system_prompt(
        self, tracking_info: ParcelTrackingResponse | None
    ) -> str:
        base_prompt = (
            "You are the SmartLogi customer support assistant. "
            "Answer clearly, politely, and concisely in the same language as the customer."
        )
        if tracking_info is None:
            return base_prompt

        history_lines = [
            f"- {entry.statut} ({entry.date_changement.isoformat()})"
            + (f": {entry.commentaire}" if entry.commentaire else "")
            for entry in tracking_info.historique[-5:]
        ]
        history_block = "\n".join(history_lines) if history_lines else "- Aucun événement"

        return (
            f"{base_prompt}\n\n"
            "Verified parcel tracking details:\n"
            f"- Tracking number: {tracking_info.tracking_number}\n"
            f"- Status: {tracking_info.statut}\n"
            f"- Priority: {tracking_info.priorite}\n"
            f"- Destination city: {tracking_info.ville_destination}\n"
            f"- Recent history:\n{history_block}"
        )

    def _build_request_body(
        self,
        api_url: str,
        payload: ChatRequest,
        tracking_info: ParcelTrackingResponse | None,
    ) -> dict:
        if self._is_openai_compatible(api_url):
            model = settings.CHATBOT_MODEL.strip() or "customer-support"
            return {
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": self._build_system_prompt(tracking_info),
                    },
                    {"role": "user", "content": payload.message},
                ],
                "temperature": 0.3,
                "max_tokens": 512,
            }

        request_body: dict = {"message": payload.message}
        if tracking_info is not None:
            request_body["context"] = {
                "tracking_number": tracking_info.tracking_number,
                "statut": tracking_info.statut,
                "priorite": tracking_info.priorite,
                "ville_destination": tracking_info.ville_destination,
            }
        return request_body

    async def ask(self, db: Session, payload: ChatRequest) -> ChatResponse:
        tracking_info: ParcelTrackingResponse | None = None
        if payload.tracking_number:
            tracking_info = self.parcel_service.track_parcel(db, payload.tracking_number)

        api_url = settings.CHATBOT_API_URL.strip()
        if not api_url:
            raise ChatbotServiceException(
                "Chatbot service is not configured (CHATBOT_API_URL is missing)",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        headers = {"Content-Type": "application/json"}
        if settings.CHATBOT_API_KEY.strip():
            headers["Authorization"] = f"Bearer {settings.CHATBOT_API_KEY.strip()}"

        request_body = self._build_request_body(api_url, payload, tracking_info)

        try:
            async with httpx.AsyncClient(timeout=settings.CHATBOT_TIMEOUT) as client:
                response = await client.post(api_url, json=request_body, headers=headers)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            logger.warning("Chatbot API request timed out")
            raise ChatbotServiceException(
                "Chatbot service timed out",
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            ) from exc
        except httpx.HTTPStatusError as exc:
            logger.warning("Chatbot API returned HTTP %s", exc.response.status_code)
            raise ChatbotServiceException(
                f"Chatbot service returned an error ({exc.response.status_code})",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc
        except httpx.RequestError as exc:
            logger.warning("Chatbot API connection error: %s", type(exc).__name__)
            raise ChatbotServiceException(
                "Unable to connect to chatbot service",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            ) from exc
        except ValueError as exc:
            logger.warning("Chatbot API returned invalid JSON")
            raise ChatbotServiceException(
                "Invalid JSON received from chatbot service",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        if not isinstance(data, dict):
            raise ChatbotServiceException(
                "Invalid response format received from chatbot API",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        reply = self._extract_reply(data)
        return ChatResponse(reply=reply, tracking_info=tracking_info)
