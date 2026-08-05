from abc import ABC, abstractmethod
from uuid import UUID

from src.domain.entities.conversation import Conversation, Message


class ConversationRepository(ABC):
    @abstractmethod
    async def get_by_id(self, conversation_id: UUID) -> Conversation | None: ...

    @abstractmethod
    async def list_by_user(self, user_id: UUID, limit: int = 20) -> list[Conversation]: ...

    @abstractmethod
    async def create(self, conversation: Conversation) -> Conversation: ...

    @abstractmethod
    async def update(self, conversation: Conversation) -> Conversation: ...

    @abstractmethod
    async def add_message(self, message: Message) -> Message: ...

    @abstractmethod
    async def get_messages(self, conversation_id: UUID, limit: int = 50) -> list[Message]: ...

    @abstractmethod
    async def store_memory(self, user_id: UUID, content: str, metadata: dict | None = None) -> str: ...

    @abstractmethod
    async def get_memories(self, user_id: UUID, limit: int = 10) -> list[dict]: ...
