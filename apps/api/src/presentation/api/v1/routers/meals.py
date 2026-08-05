from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.meal_dto import CreateMealDTO, MealItemDTO, UpdateMealDTO, VoiceLogMealDTO
from src.core.exceptions import NotFoundError
from src.domain.entities.user import User
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.meal import (
    BarcodeFoodResponse,
    CreateMealRequest,
    MealRecognitionResponse,
    MealResponse,
    RecognizeMealRequest,
    UpdateMealRequest,
    VoiceLogMealRequest,
)

router = APIRouter(prefix="/meals", tags=["meals"])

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


def _to_meal_response(meal) -> MealResponse:
    return MealResponse.model_validate(meal)


@router.get("", response_model=list[MealResponse])
async def list_meals(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[MealResponse]:
    meals = await factory.meal().list_meals(current_user.id, start, end, limit, offset)
    return [_to_meal_response(m) for m in meals]


@router.post("/recognize", response_model=MealRecognitionResponse)
async def recognize_meal(
    body: RecognizeMealRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> MealRecognitionResponse:
    _ = current_user
    try:
        result = await factory.meal().recognize_from_description(body.description)
        return MealRecognitionResponse(
            name=result["name"],
            calories=result["calories"],
            protein_g=result["protein_g"],
            carbs_g=result["carbs_g"],
            fat_g=result["fat_g"],
            confidence=result["confidence"],
            items=result["items"],
            notes=result.get("notes"),
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Meal recognition failed: {exc}",
        ) from exc


@router.post("/recognize-image", response_model=MealRecognitionResponse)
async def recognize_meal_image(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    file: UploadFile = File(...),
    hint: str | None = Form(default=None),
) -> MealRecognitionResponse:
    _ = current_user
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

    try:
        result = await factory.meal().recognize_from_image(
            image_bytes=image_bytes,
            content_type=content_type,
            hint=hint,
        )
        return MealRecognitionResponse(
            name=result["name"],
            calories=result["calories"],
            protein_g=result["protein_g"],
            carbs_g=result["carbs_g"],
            fat_g=result["fat_g"],
            confidence=result["confidence"],
            items=result["items"],
            notes=result.get("notes"),
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Image recognition failed: {exc}",
        ) from exc


@router.get("/barcode/{barcode}", response_model=BarcodeFoodResponse)
async def lookup_barcode(
    barcode: str,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> BarcodeFoodResponse:
    food = await factory.meal().lookup_barcode(barcode)
    if not food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Barcode not found")
    return BarcodeFoodResponse(**food)


@router.post("/voice-log", response_model=MealResponse, status_code=status.HTTP_201_CREATED)
async def voice_log_meal(
    body: VoiceLogMealRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> MealResponse:
    try:
        dto = VoiceLogMealDTO(**body.model_dump())
        meal = await factory.meal().voice_log_meal(current_user.id, dto)
        return _to_meal_response(meal)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Voice meal logging failed: {exc}",
        ) from exc


@router.get("/{meal_id}", response_model=MealResponse)
async def get_meal(
    meal_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> MealResponse:
    try:
        meal = await factory.meal().get_meal(meal_id, current_user.id)
        return _to_meal_response(meal)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc


@router.post("", response_model=MealResponse, status_code=status.HTTP_201_CREATED)
async def create_meal(
    body: CreateMealRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> MealResponse:
    dto = CreateMealDTO(
        name=body.name,
        meal_type=body.meal_type,
        notes=body.notes,
        logged_at=body.logged_at,
        items=[MealItemDTO(**i.model_dump(exclude={"id"})) for i in body.items],
    )
    meal = await factory.meal().create_meal(current_user.id, dto)
    return _to_meal_response(meal)


@router.patch("/{meal_id}", response_model=MealResponse)
async def update_meal(
    meal_id: UUID,
    body: UpdateMealRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> MealResponse:
    try:
        dto = UpdateMealDTO(**body.model_dump(exclude_unset=True))
        meal = await factory.meal().update_meal(meal_id, current_user.id, dto)
        return _to_meal_response(meal)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc


@router.delete("/{meal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meal(
    meal_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> None:
    try:
        await factory.meal().delete_meal(meal_id, current_user.id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc
