from fastapi import APIRouter

from app.db.session import SessionDep
from app.modules.chat.schemas import ChatRequest, ChatResponse
from app.modules.chat.service import ChatService

chat_router = APIRouter(prefix="/chat", tags=["chat"])


@chat_router.post("", response_model=ChatResponse)
async def chat_with_assistant(
    data: ChatRequest,
    session: SessionDep,
) -> ChatResponse:
    return await ChatService(session).ask(data)
