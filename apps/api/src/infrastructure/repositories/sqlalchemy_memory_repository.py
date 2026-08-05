from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.models import MemoryModel
from src.infrastructure.repositories.memory_repository import MemoryRecord


class SQLAlchemyMemoryRepository:
    """Persists long-term AI memories for context-aware coaching."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        user_id: UUID,
        content: str,
        category: str,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        payload = dict(metadata or {})
        payload["category"] = category
        now = datetime.now(UTC)
        model = MemoryModel(
            id=uuid4(),
            user_id=user_id,
            content=content,
            metadata_json=json.dumps(payload),
            created_at=now,
        )
        self._session.add(model)
        await self._session.flush()
        return self._to_record(model)

    async def search(
        self,
        *,
        user_id: UUID,
        query: str,
        limit: int = 8,
    ) -> list[MemoryRecord]:
        stmt: Select[tuple[MemoryModel]] = (
            select(MemoryModel)
            .where(MemoryModel.user_id == user_id)
            .where(MemoryModel.content.ilike(f"%{query}%"))
            .order_by(MemoryModel.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        records = [self._to_record(row) for row in result.scalars().all()]
        if records:
            return records

        # Fallback to recent memories when keyword search is empty.
        return await self.list_recent(user_id=user_id, limit=limit)

    async def list_recent(self, *, user_id: UUID, limit: int = 20) -> list[MemoryRecord]:
        stmt: Select[tuple[MemoryModel]] = (
            select(MemoryModel)
            .where(MemoryModel.user_id == user_id)
            .order_by(MemoryModel.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return [self._to_record(row) for row in result.scalars().all()]

    @staticmethod
    def _to_record(model: MemoryModel) -> MemoryRecord:
        metadata: dict[str, Any] = {}
        if model.metadata_json:
            try:
                metadata = json.loads(model.metadata_json)
            except json.JSONDecodeError:
                metadata = {}
        return MemoryRecord(
            id=model.id,
            user_id=model.user_id,
            content=model.content,
            category=str(metadata.get("category", "fact")),
            metadata=metadata,
            created_at=model.created_at,
        )
