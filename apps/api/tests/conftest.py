from __future__ import annotations

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient

from src.application.use_cases.auth_use_cases import AuthUseCases
from src.config.container import Container
from src.config.settings import Settings, get_settings
from src.domain.entities.user import User
from src.domain.interfaces.user_repository import UserRepository
from src.infrastructure.auth.jwt_service import JWTService
from src.main import create_app
from src.presentation.api.v1.routers.auth import _get_factory
from src.presentation.dependencies.container import set_container


class InMemoryUserRepository(UserRepository):
    def __init__(self) -> None:
        self._users: dict[UUID, User] = {}
        self._emails: dict[str, UUID] = {}
        self._oauth: dict[tuple[str, str], UUID] = {}

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self._users.get(user_id)

    async def get_by_email(self, email: str) -> User | None:
        user_id = self._emails.get(email.lower())
        return self._users.get(user_id) if user_id else None

    async def create(self, user: User) -> User:
        self._users[user.id] = user
        self._emails[user.email.lower()] = user.id
        return user

    async def update(self, user: User) -> User:
        self._users[user.id] = user
        self._emails[user.email.lower()] = user.id
        return user

    async def delete(self, user_id: UUID) -> bool:
        user = self._users.pop(user_id, None)
        if user:
            self._emails.pop(user.email.lower(), None)
            return True
        return False

    async def get_oauth_account(self, provider: str, provider_user_id: str) -> User | None:
        user_id = self._oauth.get((provider, provider_user_id))
        return self._users.get(user_id) if user_id else None

    async def link_oauth_account(
        self,
        user_id: UUID,
        provider: str,
        provider_user_id: str,
        access_token: str | None = None,
    ) -> None:
        self._oauth[(provider, provider_user_id)] = user_id


class TestUseCaseFactory:
    def __init__(self, auth_use_cases: AuthUseCases) -> None:
        self._auth_use_cases = auth_use_cases

    def auth(self) -> AuthUseCases:
        return self._auth_use_cases


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        jwt_secret_key="test-secret-key",
        jwt_refresh_secret_key="test-refresh-secret-key",
        jwt_algorithm="HS256",
        jwt_access_token_expire_minutes=30,
        jwt_refresh_token_expire_days=7,
        openai_api_key="test-key",
        debug=True,
    )


@pytest.fixture
def user_repository() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def auth_use_cases(test_settings: Settings, user_repository: InMemoryUserRepository) -> AuthUseCases:
    return AuthUseCases(user_repository, JWTService(test_settings))


@pytest.fixture
async def client(
    test_settings: Settings,
    auth_use_cases: AuthUseCases,
) -> AsyncGenerator[AsyncClient, None]:
    get_settings.cache_clear()

    mock_redis = AsyncMock()
    mock_redis.connect = AsyncMock()
    mock_redis.disconnect = AsyncMock()

    mock_vector = AsyncMock()
    mock_vector.connect = AsyncMock()
    mock_vector.disconnect = AsyncMock()

    container = Container()
    container.config.override(test_settings)
    container.redis_client.override(mock_redis)
    container.vector_store.override(mock_vector)
    set_container(container)

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings

    async def override_factory() -> TestUseCaseFactory:
        return TestUseCaseFactory(auth_use_cases)

    app.dependency_overrides[_get_factory] = override_factory

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client

    app.dependency_overrides.clear()
    set_container(Container())
