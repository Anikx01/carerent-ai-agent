from fastapi import APIRouter

from app.db.session import SessionDep
from app.modules.chat.schemas import ChatRequest, ChatResponse
from app.modules.chat.service import ChatService
from app.modules.users.dependencies import CurrentUser

chat_router = APIRouter(prefix="/chat", tags=["chat"])


@chat_router.post("", response_model=ChatResponse)
async def chat_with_assistant(
    data: ChatRequest,
    session: SessionDep,
) -> ChatResponse:
    return await ChatService(session).ask(data)


@chat_router.post("/me", response_model=ChatResponse)
async def chat_with_personal_assistant(
    data: ChatRequest,
    session: SessionDep,
    current_user: CurrentUser,
) -> ChatResponse:
    return await ChatService(session).ask(data, current_user=current_user)
