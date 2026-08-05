from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from redis.asyncio import Redis

from src.config.settings import settings

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class ConversationMessage:
    role: str
    content: str
    timestamp: str
    metadata: dict[str, Any] | None = None

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ConversationMessage:
        return cls(
            role=str(payload["role"]),
            content=str(payload["content"]),
            timestamp=str(payload.get("timestamp") or datetime.now(UTC).isoformat()),
            metadata=payload.get("metadata"),
        )


class ConversationMemory:
    """Short-term sliding window memory backed by Redis."""

    def __init__(
        self,
        *,
        redis: Redis | None = None,
        window_size: int | None = None,
        ttl_seconds: int | None = None,
    ) -> None:
        self._redis = redis
        self._window_size = window_size or settings.conversation_memory_window
        self._ttl_seconds = ttl_seconds or settings.conversation_memory_ttl_seconds

    def _key(self, user_id: UUID | str, conversation_id: str) -> str:
        return f"conversation:{user_id}:{conversation_id}"

    async def _client(self) -> Redis:
        if self._redis is None:
            self._redis = Redis.from_url(settings.redis_url, decode_responses=True)
        return self._redis

    async def add_message(
        self,
        *,
        user_id: UUID | str,
        conversation_id: str,
        role: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        message = ConversationMessage(
            role=role,
            content=content,
            timestamp=datetime.now(UTC).isoformat(),
            metadata=metadata,
        )
        client = await self._client()
        key = self._key(user_id, conversation_id)
        await client.rpush(key, json.dumps(asdict(message)))
        await client.ltrim(key, -self._window_size, -1)
        await client.expire(key, self._ttl_seconds)

    async def get_messages(
        self,
        *,
        user_id: UUID | str,
        conversation_id: str,
        limit: int | None = None,
    ) -> list[ConversationMessage]:
        client = await self._client()
        key = self._key(user_id, conversation_id)
        raw_messages = await client.lrange(key, 0, -1)
        messages = [ConversationMessage.from_dict(json.loads(item)) for item in raw_messages]
        if limit is not None:
            return messages[-limit:]
        return messages

    async def clear(self, *, user_id: UUID | str, conversation_id: str) -> None:
        client = await self._client()
        await client.delete(self._key(user_id, conversation_id))

    def to_langchain_messages(self, messages: list[ConversationMessage]) -> list[dict[str, str]]:
        return [{"role": message.role, "content": message.content} for message in messages]
