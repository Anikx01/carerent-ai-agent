from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions.errors import (
    BadRequestError,
    ForbiddenError,
    NotFoundError,
)
from app.modules.requests.models import RequestStatus, RequestType, ServiceRequest
from app.modules.requests.repository import RequestRepository
from app.modules.requests.schemas import (
    DiagnosticRequestCreate,
    RentalPlan,
    RentalRequestCreate,
    RequestStatusUpdate,
)
from app.modules.users.models import User, UserRole

HOME_COLLECTION_FEE_BDT = 150

ALLOWED_TRANSITIONS: dict[RequestStatus, set[RequestStatus]] = {
    RequestStatus.PENDING: {RequestStatus.CONFIRMED, RequestStatus.CANCELLED},
    RequestStatus.CONFIRMED: {RequestStatus.ACTIVE, RequestStatus.CANCELLED},
    RequestStatus.ACTIVE: {RequestStatus.COMPLETED},
    RequestStatus.COMPLETED: set(),
    RequestStatus.CANCELLED: set(),
}

STAFF_ROLES = {UserRole.ADMIN, UserRole.COORDINATOR}


class RequestService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = RequestRepository(session)

    async def create_rental_request(
        self,
        data: RentalRequestCreate,
        user: User,
    ) -> ServiceRequest:
        self._validate_preferred_date(data.preferred_date)

        seen_slugs: set[str] = set()
        snapshot: list[dict[str, Any]] = []
        total_bdt = 0

        for line in data.items:
            slug = line.slug.strip().lower()
            if slug in seen_slugs:
                raise BadRequestError(f"Duplicate equipment slug '{slug}' in request")
            seen_slugs.add(slug)

            item = await self.repo.get_equipment_for_update(slug)
            if not item or not item.is_active:
                raise NotFoundError("equipment", slug)
            if item.stock < line.quantity:
                raise BadRequestError(
                    f"Insufficient stock for '{item.name}' (available: {item.stock})"
                )

            unit_rate = (
                item.daily_rate_bdt
                if line.plan == RentalPlan.DAILY
                else item.monthly_rate_bdt
            )
            rental_cost = unit_rate * line.duration * line.quantity
            deposit_total = item.deposit_bdt * line.quantity
            line_total = rental_cost + deposit_total + item.delivery_fee_bdt

            item.stock -= line.quantity
            total_bdt += line_total

            snapshot.append(
                {
                    "slug": item.slug,
                    "name": item.name,
                    "plan": line.plan.value,
                    "quantity": line.quantity,
                    "duration": line.duration,
                    "unit_rate_bdt": unit_rate,
                    "deposit_bdt": deposit_total,
                    "delivery_fee_bdt": item.delivery_fee_bdt,
                    "line_total_bdt": line_total,
                }
            )

        service_request = ServiceRequest(
            user_id=user.id,
            request_type=RequestType.RENTAL,
            status=RequestStatus.PENDING,
            patient_name=data.patient_name.strip(),
            contact_phone=data.contact_phone.strip(),
            dhaka_zone=data.dhaka_zone.strip(),
            address=data.address.strip(),
            preferred_date=data.preferred_date,
            estimated_total_bdt=total_bdt,
            items_snapshot=snapshot,
            notes=data.notes.strip() if data.notes else None,
        )
        return await self.repo.create(service_request)

    async def create_diagnostic_request(
        self,
        data: DiagnosticRequestCreate,
        user: User,
    ) -> ServiceRequest:
        self._validate_preferred_date(data.preferred_date)

        seen_slugs: set[str] = set()
        snapshot: list[dict[str, Any]] = []
        total_bdt = 0

        for raw_slug in data.test_slugs:
            slug = raw_slug.strip().lower()
            if slug in seen_slugs:
                raise BadRequestError(f"Duplicate diagnostic test '{slug}' in request")
            seen_slugs.add(slug)

            test = await self.repo.get_diagnostic_by_slug(slug)
            if not test or not test.is_active:
                raise NotFoundError("diagnostic_test", slug)
            if not test.home_collection:
                raise BadRequestError(
                    f"Test '{test.name}' is not available for home collection"
                )

            total_bdt += test.price_bdt
            snapshot.append(
                {
                    "slug": test.slug,
                    "name": test.name,
                    "code": test.code,
                    "price_bdt": test.price_bdt,
                    "fasting_hours": test.fasting_hours,
                }
            )

        total_bdt += HOME_COLLECTION_FEE_BDT
        snapshot.append(
            {
                "label": "Home Collection Fee",
                "price_bdt": HOME_COLLECTION_FEE_BDT,
            }
        )

        service_request = ServiceRequest(
            user_id=user.id,
            request_type=RequestType.DIAGNOSTIC,
            status=RequestStatus.PENDING,
            patient_name=data.patient_name.strip(),
            contact_phone=data.contact_phone.strip(),
            dhaka_zone=data.dhaka_zone.strip(),
            address=data.address.strip(),
            preferred_date=data.preferred_date,
            estimated_total_bdt=total_bdt,
            items_snapshot=snapshot,
            notes=data.notes.strip() if data.notes else None,
        )
        return await self.repo.create(service_request)

    async def list_requests(
        self,
        user: User,
        *,
        request_type: RequestType | None = None,
        status: RequestStatus | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ServiceRequest]:
        owner_filter = None if user.role in STAFF_ROLES else user.id
        return await self.repo.list_requests(
            user_id=owner_filter,
            request_type=request_type,
            status=status,
            limit=limit,
            offset=offset,
        )

    async def get_request(self, request_id: int, user: User) -> ServiceRequest:
        service_request = await self.repo.get_by_id(request_id)
        if not service_request:
            raise NotFoundError("service_request", str(request_id))
        if user.role not in STAFF_ROLES and service_request.user_id != user.id:
            raise ForbiddenError("You can only view your own service requests")
        return service_request

    async def cancel_request(self, request_id: int, user: User) -> ServiceRequest:
        service_request = await self.get_request(request_id, user)

        if (
            user.role not in STAFF_ROLES
            and service_request.status != RequestStatus.PENDING
        ):
            raise BadRequestError("Customers can only cancel pending requests")

        return await self._apply_transition(service_request, RequestStatus.CANCELLED)

    async def update_status(
        self,
        request_id: int,
        data: RequestStatusUpdate,
    ) -> ServiceRequest:
        service_request = await self.repo.get_by_id(request_id)
        if not service_request:
            raise NotFoundError("service_request", str(request_id))

        if data.notes is not None:
            service_request.notes = data.notes.strip() or None

        return await self._apply_transition(service_request, data.status)

    async def _apply_transition(
        self,
        service_request: ServiceRequest,
        new_status: RequestStatus,
    ) -> ServiceRequest:
        allowed = ALLOWED_TRANSITIONS[service_request.status]
        if new_status not in allowed:
            raise BadRequestError(
                f"Cannot transition request from '{service_request.status.value}' "
                f"to '{new_status.value}'"
            )

        service_request.status = new_status

        if service_request.request_type == RequestType.RENTAL and new_status in {
            RequestStatus.CANCELLED,
            RequestStatus.COMPLETED,
        }:
            await self._restore_rental_stock(service_request.items_snapshot)

        await self.repo.session.flush()
        await self.repo.session.refresh(service_request)
        return service_request

    async def _restore_rental_stock(
        self,
        items_snapshot: list[dict[str, Any]],
    ) -> None:
        for entry in items_snapshot:
            slug = entry.get("slug")
            quantity = int(entry.get("quantity", 0))
            if not slug or quantity <= 0:
                continue
            item = await self.repo.get_equipment_for_update(slug)
            if item is not None:
                item.stock += quantity

    @staticmethod
    def _validate_preferred_date(preferred_date: date) -> None:
        if preferred_date < date.today():
            raise BadRequestError("preferred_date cannot be in the past")
