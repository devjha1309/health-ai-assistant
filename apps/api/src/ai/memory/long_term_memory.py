from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any
from uuid import UUID

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from src.config.settings import settings
from src.infrastructure.ai.llm_factory import build_chat_model
from src.infrastructure.repositories.memory_repository import MemoryRecord, MemoryRepository

if TYPE_CHECKING:
    from src.domain.interfaces.llm_provider import LLMProvider

logger = structlog.get_logger(__name__)

_MEMORY_EXTRACTION_PROMPT = (
    "Extract durable user preferences and health facts from the conversation. "
    "Return JSON: {\"memories\":[{\"content\":\"...\",\"category\":\"preference|fact|goal|constraint\"}]}. "
    "Only include information likely to remain useful in future sessions."
)


class LongTermMemoryService:
    """Extract, store, and retrieve long-term user memories."""

    def __init__(
        self,
        repository: MemoryRepository,
        *,
        model: str | None = None,
        api_key: str | None = None,
        llm_provider: LLMProvider | None = None,
    ) -> None:
        self._repository = repository
        self._llm_provider = llm_provider
        self._llm = build_chat_model(settings, temperature=0, model=model)
        if api_key:
            self._llm.openai_api_key = api_key

    async def extract_and_store(
        self,
        *,
        user_id: UUID,
        conversation_text: str,
        metadata: dict[str, Any] | None = None,
    ) -> list[MemoryRecord]:
        extracted = await self._extract_memories(conversation_text)
        stored: list[MemoryRecord] = []
        for item in extracted:
            record = await self._repository.create(
                user_id=user_id,
                content=item["content"],
                category=item.get("category", "fact"),
                metadata=metadata or {},
            )
            stored.append(record)
        return stored

    async def retrieve_relevant(
        self,
        *,
        user_id: UUID,
        query: str,
        limit: int = 8,
    ) -> list[MemoryRecord]:
        return await self._repository.search(user_id=user_id, query=query, limit=limit)

    async def format_context(self, *, user_id: UUID, query: str, limit: int = 8) -> str:
        memories = await self.retrieve_relevant(user_id=user_id, query=query, limit=limit)
        if not memories:
            return ""
        lines = ["Known user context:"]
        for memory in memories:
            lines.append(f"- ({memory.category}) {memory.content}")
        return "\n".join(lines)

    async def _extract_memories(self, conversation_text: str) -> list[dict[str, str]]:
        if not conversation_text.strip():
            return []

        if self._llm_provider is not None:
            content = await self._llm_provider.generate(
                prompt=conversation_text[:8000],
                system=_MEMORY_EXTRACTION_PROMPT,
                temperature=0,
            )
        else:
            response = await self._llm.ainvoke(
                [
                    SystemMessage(content=_MEMORY_EXTRACTION_PROMPT),
                    HumanMessage(content=conversation_text[:8000]),
                ]
            )
            content = str(response.content)
        match = re.search(r"\{.*\}", content, flags=re.DOTALL)
        if not match:
            return []
        try:
            payload = json.loads(match.group(0))
        except json.JSONDecodeError:
            logger.warning("memory_extraction_parse_failed")
            return []

        memories: list[dict[str, str]] = []
        for item in payload.get("memories", []):
            content_value = str(item.get("content", "")).strip()
            if content_value:
                memories.append(
                    {
                        "content": content_value,
                        "category": str(item.get("category", "fact")),
                    }
                )
        return memories
