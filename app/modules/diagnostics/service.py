from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.diagnostics.models import DiagnosticTest, TestCategory
from app.modules.diagnostics.repository import DiagnosticRepository
from app.modules.diagnostics.schemas import DiagnosticCreate, DiagnosticUpdate


class DiagnosticService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = DiagnosticRepository(session)

    async def list_tests(
        self,
        *,
        category: TestCategory | None = None,
        search: str | None = None,
        home_collection_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[DiagnosticTest]:
        return await self.repo.list_tests(
            category=category,
            search=search,
            home_collection_only=home_collection_only,
            limit=limit,
            offset=offset,
        )

    async def get_by_slug(self, slug: str) -> DiagnosticTest:
        test = await self.repo.get_by_slug(slug)
        if not test or not test.is_active:
            raise NotFoundError("diagnostic_test", slug)
        return test

    async def create_test(self, data: DiagnosticCreate) -> DiagnosticTest:
        slug = data.slug.strip().lower()
        code = data.code.strip().upper()

        if await self.repo.get_by_slug(slug):
            raise ConflictError("diagnostic_test", slug)
        if await self.repo.get_by_code(code):
            raise ConflictError("diagnostic_test code", code)

        test = DiagnosticTest(
            **data.model_dump(exclude={"slug", "code"}),
            slug=slug,
            code=code,
        )
        return await self.repo.create(test)

    async def update_test(self, slug: str, data: DiagnosticUpdate) -> DiagnosticTest:
        test = await self.repo.get_by_slug(slug)
        if not test:
            raise NotFoundError("diagnostic_test", slug)

        updates = data.model_dump(exclude_unset=True)
        if "code" in updates and updates["code"] is not None:
            new_code = updates["code"].strip().upper()
            existing = await self.repo.get_by_code(new_code)
            if existing and existing.id != test.id:
                raise ConflictError("diagnostic_test code", new_code)
            updates["code"] = new_code

        for field, value in updates.items():
            setattr(test, field, value)

        await self.repo.session.flush()
        await self.repo.session.refresh(test)
        return test

    async def deactivate_test(self, slug: str) -> None:
        test = await self.repo.get_by_slug(slug)
        if not test:
            raise NotFoundError("diagnostic_test", slug)

        test.is_active = False
        await self.repo.session.flush()
