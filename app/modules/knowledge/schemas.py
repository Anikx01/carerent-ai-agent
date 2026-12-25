from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.knowledge.models import KnowledgeSource


class KnowledgeChunkCreate(BaseModel):
    source: KnowledgeSource = KnowledgeSource.POLICY
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=10, max_length=4000)


class KnowledgeChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: KnowledgeSource
    title: str
    content: str
    created_at: datetime
    updated_at: datetime


class KnowledgeSearchHit(BaseModel):
    id: int
    source: KnowledgeSource
    title: str
    content: str
    score: float


class KnowledgeReindexResponse(BaseModel):
    policies: int
    equipment: int
    diagnostics: int
    total_chunks: int
