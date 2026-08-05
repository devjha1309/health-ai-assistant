from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from src.domain.entities.meal import Meal, MealItem


class MealRepository(ABC):
    @abstractmethod
    async def get_by_id(self, meal_id: UUID) -> Meal | None: ...

    @abstractmethod
    async def list_by_user(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Meal]: ...

    @abstractmethod
    async def create(self, meal: Meal, items: list[MealItem]) -> Meal: ...

    @abstractmethod
    async def update(self, meal: Meal) -> Meal: ...

    @abstractmethod
    async def delete(self, meal_id: UUID) -> bool: ...

    @abstractmethod
    async def get_food_by_barcode(self, barcode: str) -> dict | None: ...

    @abstractmethod
    async def upsert_food_barcode(self, barcode: str, data: dict) -> dict: ...
