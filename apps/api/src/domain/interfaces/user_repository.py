from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.entities.user import User


class UserRepository(ABC):
    @abstractmethod
    async def get_by_id(self, user_id: UUID) -> User | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def create(self, user: User) -> User: ...

    @abstractmethod
    async def update(self, user: User) -> User: ...

    @abstractmethod
    async def delete(self, user_id: UUID) -> bool: ...

    @abstractmethod
    async def get_oauth_account(self, provider: str, provider_user_id: str) -> User | None: ...

    @abstractmethod
    async def link_oauth_account(
        self,
        user_id: UUID,
        provider: str,
        provider_user_id: str,
        access_token: str | None = None,
    ) -> None: ...
