from __future__ import annotations

from uuid import UUID

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

from src.ai.memory.conversation_memory import ConversationMemory, ConversationMessage
from src.config.settings import settings
from src.infrastructure.ai.llm_factory import build_chat_model

logger = structlog.get_logger(__name__)


class SummaryMemoryService:
    """Summarize long conversations for compact context injection."""

    def __init__(
        self,
        *,
        conversation_memory: ConversationMemory | None = None,
        model: str | None = None,
        api_key: str | None = None,
        summarize_threshold: int = 16,
    ) -> None:
        self._conversation_memory = conversation_memory or ConversationMemory()
        self._summarize_threshold = summarize_threshold
        self._llm = build_chat_model(settings, temperature=0, model=model)
        if api_key:
            self._llm.openai_api_key = api_key

    async def maybe_summarize(
        self,
        *,
        user_id: UUID | str,
        conversation_id: str,
    ) -> str | None:
        messages = await self._conversation_memory.get_messages(
            user_id=user_id,
            conversation_id=conversation_id,
        )
        if len(messages) < self._summarize_threshold:
            return None
        return self.summarize_messages(messages)

    def summarize_messages(self, messages: list[ConversationMessage]) -> str:
        transcript = "\n".join(f"{message.role}: {message.content}" for message in messages)
        response = self._llm.invoke(
            [
                SystemMessage(
                    content=(
                        "Summarize the health coaching conversation. Preserve goals, restrictions, "
                        "logged activities, and open questions. Keep it concise."
                    )
                ),
                HumanMessage(content=transcript[:12000]),
            ]
        )
        return str(response.content).strip()
