from abc import ABC, abstractmethod
from typing import Any


class VectorStore(ABC):
    @abstractmethod
    async def ensure_collection(self) -> None: ...

    @abstractmethod
    async def upsert(
        self,
        id: str,
        vector: list[float],
        payload: dict[str, Any],
        sparse_vector: dict[int, float] | None = None,
    ) -> None: ...

    @abstractmethod
    async def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        filter_conditions: dict[str, Any] | None = None,
        sparse_vector: dict[int, float] | None = None,
    ) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def delete(self, ids: list[str]) -> None: ...
