from datetime import datetime, timezone
from uuid import uuid4

from src.application.dto.auth_dto import LoginDTO, RegisterDTO, TokenDTO
from src.core.exceptions import AlreadyExistsError, AuthenticationError
from src.core.security import hash_password, verify_password
from src.domain.entities.user import User
from src.domain.interfaces.user_repository import UserRepository
from src.infrastructure.auth.jwt_service import JWTService


class AuthUseCases:
    def __init__(self, user_repo: UserRepository, jwt_service: JWTService) -> None:
        self._user_repo = user_repo
        self._jwt_service = jwt_service

    async def register(self, dto: RegisterDTO) -> TokenDTO:
        existing = await self._user_repo.get_by_email(dto.email)
        if existing:
            raise AlreadyExistsError("User", "email")

        now = datetime.now(timezone.utc)
        user = User(
            id=uuid4(),
            email=dto.email,
            hashed_password=hash_password(dto.password),
            full_name=dto.full_name,
            is_active=True,
            is_verified=False,
            timezone="UTC",
            created_at=now,
            updated_at=now,
        )
        await self._user_repo.create(user)
        return self._create_tokens(str(user.id))

    async def login(self, dto: LoginDTO) -> TokenDTO:
        user = await self._user_repo.get_by_email(dto.email)
        if not user or not user.hashed_password:
            raise AuthenticationError("Invalid email or password")
        if not verify_password(dto.password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")
        if not user.is_active:
            raise AuthenticationError("Account is disabled")
        return self._create_tokens(str(user.id))

    async def refresh(self, refresh_token: str) -> TokenDTO:
        try:
            payload = self._jwt_service.decode_refresh_token(refresh_token)
        except ValueError:
            raise AuthenticationError("Invalid refresh token") from None
        return self._create_tokens(payload["sub"])

    async def google_oauth_callback(
        self,
        provider_user_id: str,
        email: str,
        full_name: str | None,
        avatar_url: str | None,
        access_token: str | None,
    ) -> TokenDTO:
        user = await self._user_repo.get_oauth_account("google", provider_user_id)
        if not user:
            user = await self._user_repo.get_by_email(email)
            if not user:
                now = datetime.now(timezone.utc)
                user = User(
                    id=uuid4(),
                    email=email,
                    hashed_password=None,
                    full_name=full_name,
                    avatar_url=avatar_url,
                    is_active=True,
                    is_verified=True,
                    timezone="UTC",
                    created_at=now,
                    updated_at=now,
                )
                await self._user_repo.create(user)
            await self._user_repo.link_oauth_account(
                user.id, "google", provider_user_id, access_token
            )
        return self._create_tokens(str(user.id))

    def _create_tokens(self, user_id: str) -> TokenDTO:
        return TokenDTO(
            access_token=self._jwt_service.create_access_token(user_id),
            refresh_token=self._jwt_service.create_refresh_token(user_id),
        )
