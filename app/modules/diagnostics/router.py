from fastapi import APIRouter, Depends, Query, status

from app.db.session import SessionDep
from app.modules.diagnostics.models import DiagnosticTest, TestCategory
from app.modules.diagnostics.schemas import (
    DiagnosticCreate,
    DiagnosticResponse,
    DiagnosticUpdate,
)
from app.modules.diagnostics.service import DiagnosticService
from app.modules.users.dependencies import require_roles
from app.modules.users.models import UserRole

diagnostics_router = APIRouter(prefix="/diagnostics", tags=["diagnostics"])


@diagnostics_router.get("", response_model=list[DiagnosticResponse])
async def list_diagnostics(
    session: SessionDep,
    category: TestCategory | None = None,
    search: str | None = Query(default=None, min_length=1, max_length=100),
    home_collection_only: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[DiagnosticTest]:
    return await DiagnosticService(session).list_tests(
        category=category,
        search=search,
        home_collection_only=home_collection_only,
        limit=limit,
        offset=offset,
    )


@diagnostics_router.get("/{slug}", response_model=DiagnosticResponse)
async def get_diagnostic(slug: str, session: SessionDep) -> DiagnosticTest:
    return await DiagnosticService(session).get_by_slug(slug)


@diagnostics_router.post(
    "",
    response_model=DiagnosticResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.COORDINATOR))],
)
async def create_diagnostic(
    data: DiagnosticCreate,
    session: SessionDep,
) -> DiagnosticTest:
    return await DiagnosticService(session).create_test(data)


@diagnostics_router.patch(
    "/{slug}",
    response_model=DiagnosticResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.COORDINATOR))],
)
async def update_diagnostic(
    slug: str,
    data: DiagnosticUpdate,
    session: SessionDep,
) -> DiagnosticTest:
    return await DiagnosticService(session).update_test(slug, data)


@diagnostics_router.delete(
    "/{slug}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def deactivate_diagnostic(slug: str, session: SessionDep) -> None:
    await DiagnosticService(session).deactivate_test(slug)
