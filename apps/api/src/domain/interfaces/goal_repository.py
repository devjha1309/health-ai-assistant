from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.entities.goal import Goal


class GoalRepository(ABC):
    @abstractmethod
    async def get_by_id(self, goal_id: UUID) -> Goal | None: ...

    @abstractmethod
    async def list_by_user(self, user_id: UUID, status: str | None = None) -> list[Goal]: ...

    @abstractmethod
    async def create(self, goal: Goal) -> Goal: ...

    @abstractmethod
    async def update(self, goal: Goal) -> Goal: ...

    @abstractmethod
    async def delete(self, goal_id: UUID) -> bool: ...
