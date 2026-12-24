from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.diagnostics.models import DiagnosticTest, TestCategory


class DiagnosticRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_tests(
        self,
        *,
        category: TestCategory | None = None,
        search: str | None = None,
        home_collection_only: bool = False,
        include_inactive: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[DiagnosticTest]:
        stmt = select(DiagnosticTest)
        if not include_inactive:
            stmt = stmt.where(DiagnosticTest.is_active.is_(True))
        if category is not None:
            stmt = stmt.where(DiagnosticTest.category == category)
        if home_collection_only:
            stmt = stmt.where(DiagnosticTest.home_collection.is_(True))
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    DiagnosticTest.name.ilike(pattern),
                    DiagnosticTest.code.ilike(pattern),
                    DiagnosticTest.description.ilike(pattern),
                )
            )
        stmt = stmt.order_by(DiagnosticTest.id.asc()).limit(limit).offset(offset)
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_slug(self, slug: str) -> DiagnosticTest | None:
        stmt = select(DiagnosticTest).where(DiagnosticTest.slug == slug.strip().lower())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_by_code(self, code: str) -> DiagnosticTest | None:
        stmt = select(DiagnosticTest).where(DiagnosticTest.code == code.strip().upper())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def create(self, test: DiagnosticTest) -> DiagnosticTest:
        self.session.add(test)
        await self.session.flush()
        await self.session.refresh(test)
        return test
