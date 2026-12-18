from pydantic import BaseModel, Field

from app.modules.parcels.schemas import ParcelTrackingResponse


class ChatRequest(BaseModel):
    """Payload for asking the SmartLogi customer support chatbot."""

    message: str = Field(..., min_length=1, max_length=2000)
    tracking_number: str | None = Field(default=None, min_length=3, max_length=50)


class ChatResponse(BaseModel):
    """Response from the SmartLogi customer support chatbot."""

    reply: str
    tracking_info: ParcelTrackingResponse | None = None
