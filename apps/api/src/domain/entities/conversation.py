from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class Message(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    metadata: dict | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class Conversation(BaseModel):
    id: UUID
    user_id: UUID
    title: str | None = None
    context_type: str = "general"
    is_active: bool = True
    created_at: datetime
    updated_at: datetime
    messages: list[Message] = []

    model_config = {"from_attributes": True}
