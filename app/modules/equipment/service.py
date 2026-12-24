from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions.errors import ConflictError, NotFoundError
from app.modules.equipment.models import EquipmentCategory, EquipmentItem
from app.modules.equipment.repository import EquipmentRepository
from app.modules.equipment.schemas import EquipmentCreate, EquipmentUpdate


class EquipmentService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = EquipmentRepository(session)

    async def list_items(
        self,
        *,
        category: EquipmentCategory | None = None,
        search: str | None = None,
        in_stock_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[EquipmentItem]:
        return await self.repo.list_items(
            category=category,
            search=search,
            in_stock_only=in_stock_only,
            limit=limit,
            offset=offset,
        )

    async def get_by_slug(self, slug: str) -> EquipmentItem:
        item = await self.repo.get_by_slug(slug)
        if not item or not item.is_active:
            raise NotFoundError("equipment", slug)
        return item

    async def create_item(self, data: EquipmentCreate) -> EquipmentItem:
        slug = data.slug.strip().lower()
        if await self.repo.get_by_slug(slug):
            raise ConflictError("equipment", slug)

        item = EquipmentItem(**data.model_dump(exclude={"slug"}), slug=slug)
        return await self.repo.create(item)

    async def update_item(self, slug: str, data: EquipmentUpdate) -> EquipmentItem:
        item = await self.repo.get_by_slug(slug)
        if not item:
            raise NotFoundError("equipment", slug)

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(item, field, value)

        await self.repo.session.flush()
        await self.repo.session.refresh(item)
        return item

    async def deactivate_item(self, slug: str) -> None:
        item = await self.repo.get_by_slug(slug)
        if not item:
            raise NotFoundError("equipment", slug)

        item.is_active = False
        await self.repo.session.flush()
