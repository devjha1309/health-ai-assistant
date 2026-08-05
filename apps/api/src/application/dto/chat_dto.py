from pydantic import BaseModel


class ChatMessageDTO(BaseModel):
    message: str
    conversation_id: str | None = None
    context_type: str = "general"


class CreateConversationDTO(BaseModel):
    title: str | None = None
    context_type: str = "general"
