from typing import Literal

from pydantic import BaseModel, Field

from app.modules.knowledge.models import KnowledgeSource


class ChatHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1500)
    top_k: int = Field(default=5, ge=1, le=10)
    source: KnowledgeSource | None = None
    history: list[ChatHistoryMessage] = Field(default_factory=list, max_length=10)


class ChatSourceCitation(BaseModel):
    id: int
    source: KnowledgeSource
    title: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    model: str
    grounded: bool
    tools_used: list[str] = Field(default_factory=list)
    sources: list[ChatSourceCitation] = Field(default_factory=list)
