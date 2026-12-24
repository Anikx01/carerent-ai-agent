from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions.errors import (
    BadRequestError,
    ConflictError,
    NotFoundError,
    UnauthorizedError,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.users.models import User, UserRole
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import (
    TokenResponse,
    UserAdminUpdate,
    UserLogin,
    UserRegister,
    UserResponse,
)


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = UserRepository(session)

    async def register(self, data: UserRegister) -> User:
        normalized_email = data.email.lower().strip()
        if await self.repo.get_by_email(normalized_email):
            raise ConflictError("user", normalized_email)

        user = User(
            full_name=data.full_name.strip(),
            email=normalized_email,
            phone=data.phone.strip(),
            hashed_password=hash_password(data.password),
            role=UserRole.CUSTOMER,
        )
        return await self.repo.create(user)

    async def login(self, data: UserLogin) -> TokenResponse:
        user = await self.repo.get_by_email(data.email)
        if not user or not verify_password(data.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise UnauthorizedError("Account is inactive")

        token = create_access_token(user_id=user.id, role=user.role.value)
        return TokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )

    async def list_users(self) -> list[User]:
        return await self.repo.list_all()

    async def update_user(
        self,
        user_id: int,
        data: UserAdminUpdate,
        actor_id: int,
    ) -> User:
        user = await self.repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("user", str(user_id))

        if user.id == actor_id:
            if data.is_active is False:
                raise BadRequestError("You cannot deactivate your own account")
            if data.role is not None and data.role != UserRole.ADMIN:
                raise BadRequestError("You cannot demote your own admin role")

        if data.role is not None:
            user.role = data.role
        if data.is_active is not None:
            user.is_active = data.is_active

        await self.repo.session.flush()
        await self.repo.session.refresh(user)
        return user
