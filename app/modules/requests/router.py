from fastapi import APIRouter, Depends, Query, status

from app.db.session import SessionDep
from app.modules.requests.models import RequestStatus, RequestType, ServiceRequest
from app.modules.requests.schemas import (
    DiagnosticRequestCreate,
    RentalRequestCreate,
    RequestStatusUpdate,
    ServiceRequestResponse,
)
from app.modules.requests.service import RequestService
from app.modules.users.dependencies import CurrentUser, require_roles
from app.modules.users.models import UserRole

requests_router = APIRouter(prefix="/requests", tags=["requests"])


@requests_router.post(
    "/rentals",
    response_model=ServiceRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_rental_request(
    data: RentalRequestCreate,
    session: SessionDep,
    current_user: CurrentUser,
) -> ServiceRequest:
    return await RequestService(session).create_rental_request(data, current_user)


@requests_router.post(
    "/diagnostics",
    response_model=ServiceRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_diagnostic_request(
    data: DiagnosticRequestCreate,
    session: SessionDep,
    current_user: CurrentUser,
) -> ServiceRequest:
    return await RequestService(session).create_diagnostic_request(data, current_user)


@requests_router.get("", response_model=list[ServiceRequestResponse])
async def list_requests(
    session: SessionDep,
    current_user: CurrentUser,
    request_type: RequestType | None = None,
    status_filter: RequestStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[ServiceRequest]:
    return await RequestService(session).list_requests(
        current_user,
        request_type=request_type,
        status=status_filter,
        limit=limit,
        offset=offset,
    )


@requests_router.get("/{request_id}", response_model=ServiceRequestResponse)
async def get_request(
    request_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> ServiceRequest:
    return await RequestService(session).get_request(request_id, current_user)


@requests_router.post("/{request_id}/cancel", response_model=ServiceRequestResponse)
async def cancel_request(
    request_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> ServiceRequest:
    return await RequestService(session).cancel_request(request_id, current_user)


@requests_router.patch(
    "/{request_id}/status",
    response_model=ServiceRequestResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.COORDINATOR))],
)
async def update_request_status(
    request_id: int,
    data: RequestStatusUpdate,
    session: SessionDep,
) -> ServiceRequest:
    return await RequestService(session).update_status(request_id, data)
