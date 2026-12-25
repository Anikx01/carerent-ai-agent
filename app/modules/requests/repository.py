from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.diagnostics.models import DiagnosticTest
from app.modules.equipment.models import EquipmentItem
from app.modules.requests.models import RequestStatus, RequestType, ServiceRequest


class RequestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, request_id: int) -> ServiceRequest | None:
        return await self.session.get(ServiceRequest, request_id)

    async def list_requests(
        self,
        *,
        user_id: int | None = None,
        request_type: RequestType | None = None,
        status: RequestStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ServiceRequest]:
        stmt = select(ServiceRequest)
        if user_id is not None:
            stmt = stmt.where(ServiceRequest.user_id == user_id)
        if request_type is not None:
            stmt = stmt.where(ServiceRequest.request_type == request_type)
        if status is not None:
            stmt = stmt.where(ServiceRequest.status == status)
        stmt = (
            stmt.order_by(ServiceRequest.created_at.desc(), ServiceRequest.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def get_equipment_for_update(self, slug: str) -> EquipmentItem | None:
        stmt = (
            select(EquipmentItem)
            .where(EquipmentItem.slug == slug.strip().lower())
            .with_for_update()
        )
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def get_diagnostic_by_slug(self, slug: str) -> DiagnosticTest | None:
        stmt = select(DiagnosticTest).where(DiagnosticTest.slug == slug.strip().lower())
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def create(self, service_request: ServiceRequest) -> ServiceRequest:
        self.session.add(service_request)
        await self.session.flush()
        await self.session.refresh(service_request)
        return service_request
