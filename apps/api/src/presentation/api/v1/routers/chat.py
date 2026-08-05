import json
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.chat_dto import ChatMessageDTO, CreateConversationDTO
from src.core.exceptions import NotFoundError
from src.domain.entities.user import User
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.chat import (
    ChatMessageRequest,
    ConversationResponse,
    CreateConversationRequest,
    MessageResponse,
)

router = APIRouter(prefix="/chat", tags=["chat"])

_ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
    "image/gif",
}
_MAX_IMAGE_BYTES = 4 * 1024 * 1024


def _get_factory(
    session: Annotated[AsyncSession, Depends(get_session)],
    container: Annotated[object, Depends(get_container)],
) -> UseCaseFactory:
    return UseCaseFactory(session, container)


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> list[ConversationResponse]:
    conversations = await factory.chat().list_conversations(current_user.id)
    return [ConversationResponse.model_validate(c) for c in conversations]


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    body: CreateConversationRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> ConversationResponse:
    conv = await factory.chat().create_conversation(
        current_user.id, CreateConversationDTO(**body.model_dump())
    )
    return ConversationResponse.model_validate(conv)


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    conversation_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> list[MessageResponse]:
    try:
        messages = await factory.chat().get_messages(conversation_id, current_user.id)
        return [MessageResponse.model_validate(m) for m in messages]
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc


@router.post("/stream")
async def stream_chat(
    body: ChatMessageRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> StreamingResponse:
    dto = ChatMessageDTO(**body.model_dump())

    async def event_generator():
        async for chunk in factory.chat().stream_chat(current_user.id, dto):
            event_data = json.dumps({"content": chunk})
            yield f"data: {event_data}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/stream-image")
async def stream_meal_image(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    file: UploadFile = File(...),
    conversation_id: str | None = Form(default=None),
    message: str | None = Form(default=None),
) -> StreamingResponse:
    content_type = (file.content_type or "image/jpeg").lower()
    if content_type not in _ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image type. Use JPEG, PNG, WebP, or GIF.",
        )

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty image upload")
    if len(image_bytes) > _MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image too large. Max size is 4MB.",
        )

    async def event_generator():
        async for chunk in factory.chat().stream_meal_image(
            current_user.id,
            image_bytes=image_bytes,
            content_type=content_type,
            conversation_id=conversation_id,
            hint=message,
        ):
            event_data = json.dumps({"content": chunk})
            yield f"data: {event_data}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
