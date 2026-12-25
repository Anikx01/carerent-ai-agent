from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.knowledge.models import KnowledgeChunk, KnowledgeSource


class KnowledgeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, chunk_id: int) -> KnowledgeChunk | None:
        return await self.session.get(KnowledgeChunk, chunk_id)

    async def list_chunks(
        self,
        *,
        source: KnowledgeSource | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeChunk]:
        stmt = select(KnowledgeChunk)
        if source is not None:
            stmt = stmt.where(KnowledgeChunk.source == source)
        stmt = stmt.order_by(KnowledgeChunk.id.asc()).limit(limit).offset(offset)
        return list((await self.session.execute(stmt)).scalars().all())

    async def create(self, chunk: KnowledgeChunk) -> KnowledgeChunk:
        self.session.add(chunk)
        await self.session.flush()
        await self.session.refresh(chunk)
        return chunk

    async def create_many(self, chunks: list[KnowledgeChunk]) -> None:
        self.session.add_all(chunks)
        await self.session.flush()

    async def delete_chunk(self, chunk: KnowledgeChunk) -> None:
        await self.session.delete(chunk)
        await self.session.flush()

    async def clear_all(self) -> None:
        await self.session.execute(delete(KnowledgeChunk))
        await self.session.flush()

    async def search_similar(
        self,
        query_embedding: list[float],
        *,
        top_k: int = 5,
        source: KnowledgeSource | None = None,
    ) -> list[tuple[KnowledgeChunk, float]]:
        distance = KnowledgeChunk.embedding.cosine_distance(query_embedding).label(
            "distance"
        )
        stmt = select(KnowledgeChunk, distance)
        if source is not None:
            stmt = stmt.where(KnowledgeChunk.source == source)
        stmt = stmt.order_by(distance.asc()).limit(top_k)

        rows = (await self.session.execute(stmt)).all()
        results: list[tuple[KnowledgeChunk, float]] = []
        for chunk, dist in rows:
            score = round(max(0.0, min(1.0, 1.0 - float(dist))), 4)
            results.append((chunk, score))
        return results
