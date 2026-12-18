from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.modules.chatbot.schemas import ChatRequest, ChatResponse
from app.modules.chatbot.service import ChatbotService

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])
service = ChatbotService()


@router.post(
    "/ask",
    response_model=ChatResponse,
    summary="Ask the SmartLogi customer support chatbot",
)
async def ask_chatbot(
    payload: ChatRequest, db: Session = Depends(get_db)
) -> ChatResponse:
    return await service.ask(db, payload)
