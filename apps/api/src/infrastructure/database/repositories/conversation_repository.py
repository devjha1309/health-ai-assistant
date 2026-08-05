import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.domain.entities.conversation import Conversation, Message
from src.domain.interfaces.conversation_repository import ConversationRepository
from src.infrastructure.database.models import ConversationModel, MemoryModel, MessageModel


class SQLAlchemyConversationRepository(ConversationRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _message_to_entity(self, model: MessageModel) -> Message:
        metadata = json.loads(model.metadata_json) if model.metadata_json else None
        return Message(
            id=model.id,
            conversation_id=model.conversation_id,
            role=model.role,
            content=model.content,
            metadata=metadata,
            created_at=model.created_at,
        )

    def _to_entity(
        self,
        model: ConversationModel,
        *,
        include_messages: bool = False,
    ) -> Conversation:
        messages: list[Message] = []
        if include_messages:
            messages = [self._message_to_entity(item) for item in model.messages]
        return Conversation(
            id=model.id,
            user_id=model.user_id,
            title=model.title,
            context_type=model.context_type,
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
            messages=messages,
        )

    async def get_by_id(self, conversation_id: UUID) -> Conversation | None:
        result = await self._session.execute(
            select(ConversationModel)
            .options(selectinload(ConversationModel.messages))
            .where(ConversationModel.id == conversation_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model, include_messages=True) if model else None

    async def list_by_user(self, user_id: UUID, limit: int = 20) -> list[Conversation]:
        result = await self._session.execute(
            select(ConversationModel)
            .where(ConversationModel.user_id == user_id)
            .order_by(ConversationModel.updated_at.desc())
            .limit(limit)
        )
        return [self._to_entity(model) for model in result.scalars().all()]

    async def create(self, conversation: Conversation) -> Conversation:
        model = ConversationModel(
            id=conversation.id,
            user_id=conversation.user_id,
            title=conversation.title,
            context_type=conversation.context_type,
            is_active=conversation.is_active,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def update(self, conversation: Conversation) -> Conversation:
        result = await self._session.execute(
            select(ConversationModel).where(ConversationModel.id == conversation.id)
        )
        model = result.scalar_one()
        model.title = conversation.title
        model.context_type = conversation.context_type
        model.is_active = conversation.is_active
        model.updated_at = conversation.updated_at
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def add_message(self, message: Message) -> Message:
        model = MessageModel(
            id=message.id,
            conversation_id=message.conversation_id,
            role=message.role,
            content=message.content,
            metadata_json=json.dumps(message.metadata) if message.metadata else None,
            created_at=message.created_at,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._message_to_entity(model)

    async def get_messages(self, conversation_id: UUID, limit: int = 50) -> list[Message]:
        result = await self._session.execute(
            select(MessageModel)
            .where(MessageModel.conversation_id == conversation_id)
            .order_by(MessageModel.created_at.asc())
            .limit(limit)
        )
        return [self._message_to_entity(m) for m in result.scalars().all()]

    async def store_memory(self, user_id: UUID, content: str, metadata: dict | None = None) -> str:
        model = MemoryModel(
            user_id=user_id,
            content=content,
            metadata_json=json.dumps(metadata) if metadata else None,
        )
        self._session.add(model)
        await self._session.flush()
        return str(model.id)

    async def get_memories(self, user_id: UUID, limit: int = 10) -> list[dict]:
        result = await self._session.execute(
            select(MemoryModel)
            .where(MemoryModel.user_id == user_id)
            .order_by(MemoryModel.created_at.desc())
            .limit(limit)
        )
        memories = []
        for m in result.scalars().all():
            meta = json.loads(m.metadata_json) if m.metadata_json else None
            memories.append({"id": str(m.id), "content": m.content, "metadata": meta})
        return memories
