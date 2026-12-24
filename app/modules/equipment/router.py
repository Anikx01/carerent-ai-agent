from fastapi import APIRouter, Depends, Query, status

from app.db.session import SessionDep
from app.modules.equipment.models import EquipmentCategory, EquipmentItem
from app.modules.equipment.schemas import (
    EquipmentCreate,
    EquipmentResponse,
    EquipmentUpdate,
)
from app.modules.equipment.service import EquipmentService
from app.modules.users.dependencies import require_roles
from app.modules.users.models import UserRole

equipment_router = APIRouter(prefix="/equipment", tags=["equipment"])


@equipment_router.get("", response_model=list[EquipmentResponse])
async def list_equipment(
    session: SessionDep,
    category: EquipmentCategory | None = None,
    search: str | None = Query(default=None, min_length=1, max_length=100),
    in_stock_only: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[EquipmentItem]:
    return await EquipmentService(session).list_items(
        category=category,
        search=search,
        in_stock_only=in_stock_only,
        limit=limit,
        offset=offset,
    )


@equipment_router.get("/{slug}", response_model=EquipmentResponse)
async def get_equipment(slug: str, session: SessionDep) -> EquipmentItem:
    return await EquipmentService(session).get_by_slug(slug)


@equipment_router.post(
    "",
    response_model=EquipmentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.COORDINATOR))],
)
async def create_equipment(
    data: EquipmentCreate,
    session: SessionDep,
) -> EquipmentItem:
    return await EquipmentService(session).create_item(data)


@equipment_router.patch(
    "/{slug}",
    response_model=EquipmentResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.COORDINATOR))],
)
async def update_equipment(
    slug: str,
    data: EquipmentUpdate,
    session: SessionDep,
) -> EquipmentItem:
    return await EquipmentService(session).update_item(slug, data)


@equipment_router.delete(
    "/{slug}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def deactivate_equipment(slug: str, session: SessionDep) -> None:
    await EquipmentService(session).deactivate_item(slug)
