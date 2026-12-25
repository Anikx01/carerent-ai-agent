from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions.errors import NotFoundError
from app.modules.diagnostics.models import DiagnosticTest
from app.modules.equipment.models import EquipmentItem
from app.modules.knowledge.embeddings import GeminiEmbeddingClient
from app.modules.knowledge.models import KnowledgeChunk, KnowledgeSource
from app.modules.knowledge.policies import CARERENT_POLICIES
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.knowledge.schemas import (
    KnowledgeChunkCreate,
    KnowledgeReindexResponse,
    KnowledgeSearchHit,
)


class KnowledgeService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = KnowledgeRepository(session)
        self.embedder = GeminiEmbeddingClient()

    async def list_chunks(
        self,
        *,
        source: KnowledgeSource | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[KnowledgeChunk]:
        return await self.repo.list_chunks(source=source, limit=limit, offset=offset)

    async def create_chunk(self, data: KnowledgeChunkCreate) -> KnowledgeChunk:
        text = f"{data.title.strip()}\n\n{data.content.strip()}"
        vector = (await self.embedder.embed_documents([text]))[0]
        chunk = KnowledgeChunk(
            source=data.source,
            title=data.title.strip(),
            content=data.content.strip(),
            embedding=vector,
        )
        return await self.repo.create(chunk)

    async def delete_chunk(self, chunk_id: int) -> None:
        chunk = await self.repo.get_by_id(chunk_id)
        if not chunk:
            raise NotFoundError("knowledge_chunk", str(chunk_id))
        await self.repo.delete_chunk(chunk)

    async def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        source: KnowledgeSource | None = None,
    ) -> list[KnowledgeSearchHit]:
        query_vector = await self.embedder.embed_query(query.strip())
        matches = await self.repo.search_similar(
            query_vector,
            top_k=top_k,
            source=source,
        )
        return [
            KnowledgeSearchHit(
                id=chunk.id,
                source=chunk.source,
                title=chunk.title,
                content=chunk.content,
                score=score,
            )
            for chunk, score in matches
        ]

    async def reindex_all(self) -> KnowledgeReindexResponse:
        pending_records: list[tuple[KnowledgeSource, str, str]] = []

        # 1. Policy chunks
        for title, content in CARERENT_POLICIES:
            pending_records.append((KnowledgeSource.POLICY, title, content))

        # 2. Active equipment catalog chunks
        equipment_items = list(
            (
                await self.session.execute(
                    select(EquipmentItem)
                    .where(EquipmentItem.is_active.is_(True))
                    .order_by(EquipmentItem.id.asc())
                )
            )
            .scalars()
            .all()
        )
        for item in equipment_items:
            content = (
                f"Equipment: {item.name} (slug: {item.slug}, category: {item.category.value}). "
                f"Daily rate: {item.daily_rate_bdt} BDT, monthly rate: {item.monthly_rate_bdt} BDT, "
                f"refundable deposit: {item.deposit_bdt} BDT, Dhaka delivery fee: {item.delivery_fee_bdt} BDT. "
                f"Current stock: {item.stock}. "
                f"Prescription required: {'yes' if item.requires_prescription else 'no'}. "
                f"Needs refills: {'yes' if item.requires_refill else 'no'}. "
                f"Specs: {item.specs}. {item.description}"
            )
            pending_records.append((KnowledgeSource.EQUIPMENT, item.name, content))

        # 3. Active diagnostic test chunks
        diagnostic_tests = list(
            (
                await self.session.execute(
                    select(DiagnosticTest)
                    .where(DiagnosticTest.is_active.is_(True))
                    .order_by(DiagnosticTest.id.asc())
                )
            )
            .scalars()
            .all()
        )
        for test in diagnostic_tests:
            fasting_note = (
                f"{test.fasting_hours} hours fasting required"
                if test.fasting_hours > 0
                else "no fasting required"
            )
            content = (
                f"Diagnostic Test: {test.name} (code: {test.code}, slug: {test.slug}, "
                f"category: {test.category.value}). Price: {test.price_bdt} BDT plus 150 BDT "
                f"home collection fee. Sample type: {test.sample_type}. "
                f"Fasting: {fasting_note}. Report turnaround: {test.report_hours} hours. "
                f"Home collection available: {'yes' if test.home_collection else 'no'}. "
                f"Details: {test.details}. {test.description}"
            )
            pending_records.append((KnowledgeSource.DIAGNOSTIC, test.name, content))

        # Generate all embeddings BEFORE clearing existing rows so API errors never wipe data
        texts = [f"{title}\n\n{content}" for _, title, content in pending_records]
        vectors = await self.embedder.embed_documents(texts)

        await self.repo.clear_all()
        chunks = [
            KnowledgeChunk(
                source=source,
                title=title,
                content=content,
                embedding=vector,
            )
            for (source, title, content), vector in zip(
                pending_records, vectors, strict=True
            )
        ]
        await self.repo.create_many(chunks)

        return KnowledgeReindexResponse(
            policies=len(CARERENT_POLICIES),
            equipment=len(equipment_items),
            diagnostics=len(diagnostic_tests),
            total_chunks=len(chunks),
        )
