from fastapi import APIRouter, Depends, Query, status

from app.db.session import SessionDep
from app.modules.knowledge.models import KnowledgeChunk, KnowledgeSource
from app.modules.knowledge.schemas import (
    KnowledgeChunkCreate,
    KnowledgeChunkResponse,
    KnowledgeReindexResponse,
    KnowledgeSearchHit,
)
from app.modules.knowledge.service import KnowledgeService
from app.modules.users.dependencies import require_roles
from app.modules.users.models import UserRole

knowledge_router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@knowledge_router.get("/search", response_model=list[KnowledgeSearchHit])
async def search_knowledge(
    session: SessionDep,
    q: str = Query(min_length=2, max_length=300),
    top_k: int = Query(default=5, ge=1, le=20),
    source: KnowledgeSource | None = None,
) -> list[KnowledgeSearchHit]:
    return await KnowledgeService(session).search(q, top_k=top_k, source=source)


@knowledge_router.get(
    "/chunks",
    response_model=list[KnowledgeChunkResponse],
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.COORDINATOR))],
)
async def list_chunks(
    session: SessionDep,
    source: KnowledgeSource | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[KnowledgeChunk]:
    return await KnowledgeService(session).list_chunks(
        source=source,
        limit=limit,
        offset=offset,
    )


@knowledge_router.post(
    "/chunks",
    response_model=KnowledgeChunkResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.COORDINATOR))],
)
async def create_chunk(
    data: KnowledgeChunkCreate,
    session: SessionDep,
) -> KnowledgeChunk:
    return await KnowledgeService(session).create_chunk(data)


@knowledge_router.post(
    "/reindex",
    response_model=KnowledgeReindexResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def reindex_knowledge(session: SessionDep) -> KnowledgeReindexResponse:
    return await KnowledgeService(session).reindex_all()


@knowledge_router.delete(
    "/chunks/{chunk_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def delete_chunk(chunk_id: int, session: SessionDep) -> None:
    await KnowledgeService(session).delete_chunk(chunk_id)
