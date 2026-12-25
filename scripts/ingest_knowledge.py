import asyncio

from app.db.session import SessionLocal
from app.modules.knowledge.service import KnowledgeService


async def main() -> None:
    async with SessionLocal() as session:
        result = await KnowledgeService(session).reindex_all()
        await session.commit()
        print(
            f"Knowledge indexed -> policies: {result.policies}, "
            f"equipment: {result.equipment}, diagnostics: {result.diagnostics}, "
            f"total: {result.total_chunks}"
        )


if __name__ == "__main__":
    asyncio.run(main())
