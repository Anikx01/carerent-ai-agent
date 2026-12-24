from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.equipment.models import EquipmentCategory, EquipmentItem


class EquipmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_items(
        self,
        *,
        category: EquipmentCategory | None = None,
        search: str | None = None,
        in_stock_only: bool = False,
        include_inactive: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> list[EquipmentItem]:
        stmt = select(EquipmentItem)
        if not include_inactive:
            stmt = stmt.where(EquipmentItem.is_active.is_(True))
        if category is not None:
            stmt = stmt.where(EquipmentItem.category == category)
        if in_stock_only:
            stmt = stmt.where(EquipmentItem.stock > 0)
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    EquipmentItem.name.ilike(pattern),
                    EquipmentItem.description.ilike(pattern),
                )
            )
        stmt = stmt.order_by(EquipmentItem.id.asc()).limit(limit).offset(offset)
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_by_slug(self, slug: str) -> EquipmentItem | None:
        stmt = select(EquipmentItem).where(EquipmentItem.slug == slug.strip().lower())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def create(self, item: EquipmentItem) -> EquipmentItem:
        self.session.add(item)
        await self.session.flush()
        await self.session.refresh(item)
        return item
