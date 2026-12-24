from fastapi import APIRouter, Depends, status

from app.db.session import SessionDep
from app.modules.users.dependencies import CurrentUser, require_roles
from app.modules.users.models import User, UserRole
from app.modules.users.schemas import (
    TokenResponse,
    UserAdminUpdate,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.modules.users.service import UserService

auth_router = APIRouter(prefix="/auth", tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])


@auth_router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(data: UserRegister, session: SessionDep) -> User:
    return await UserService(session).register(data)


@auth_router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, session: SessionDep) -> TokenResponse:
    return await UserService(session).login(data)


@auth_router.get("/me", response_model=UserResponse)
async def me(current_user: CurrentUser) -> User:
    return current_user


@users_router.get(
    "",
    response_model=list[UserResponse],
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
async def list_users(session: SessionDep) -> list[User]:
    return await UserService(session).list_users()


@users_router.patch(
    "/{user_id}",
    response_model=UserResponse,
)
async def update_user(
    user_id: int,
    data: UserAdminUpdate,
    session: SessionDep,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    return await UserService(session).update_user(
        user_id=user_id,
        data=data,
        actor_id=admin.id,
    )
