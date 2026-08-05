from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID


@dataclass(slots=True)
class MemoryRecord:
    id: UUID
    user_id: UUID
    content: str
    category: str
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None
    relevance_score: float | None = None


class MemoryRepository(Protocol):
    async def create(
        self,
        *,
        user_id: UUID,
        content: str,
        category: str,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord: ...

    async def search(
        self,
        *,
        user_id: UUID,
        query: str,
        limit: int = 8,
    ) -> list[MemoryRecord]: ...

    async def list_recent(self, *, user_id: UUID, limit: int = 20) -> list[MemoryRecord]: ...
