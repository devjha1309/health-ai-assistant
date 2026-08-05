from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.subscription_dto import SubscribeDTO, UpdateSubscriptionDTO
from src.core.exceptions import NotFoundError, ValidationError
from src.domain.entities.user import User
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.subscription import (
    PlanInfoResponse,
    SubscribeRequest,
    SubscriptionResponse,
    UpdateSubscriptionRequest,
)

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])


def _get_factory(
    session: Annotated[AsyncSession, Depends(get_session)],
    container: Annotated[object, Depends(get_container)],
) -> UseCaseFactory:
    return UseCaseFactory(session, container)


@router.get("/plans")
async def list_plans(
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> dict[str, PlanInfoResponse]:
    plans = await factory.subscription().get_plans()
    return {k: PlanInfoResponse(**v) for k, v in plans.items()}


@router.get("/me", response_model=SubscriptionResponse | None)
async def get_subscription(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> SubscriptionResponse | None:
    sub = await factory.subscription().get_subscription(current_user.id)
    return SubscriptionResponse.model_validate(sub) if sub else None


@router.post("", response_model=SubscriptionResponse, status_code=status.HTTP_201_CREATED)
async def subscribe(
    body: SubscribeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> SubscriptionResponse:
    try:
        sub = await factory.subscription().subscribe(
            current_user.id, SubscribeDTO(**body.model_dump())
        )
        return SubscriptionResponse.model_validate(sub)
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message) from exc


@router.patch("/me", response_model=SubscriptionResponse)
async def update_subscription(
    body: UpdateSubscriptionRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> SubscriptionResponse:
    try:
        dto = UpdateSubscriptionDTO(**body.model_dump(exclude_unset=True))
        sub = await factory.subscription().update_subscription(current_user.id, dto)
        return SubscriptionResponse.model_validate(sub)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc


@router.post("/me/cancel", response_model=SubscriptionResponse)
async def cancel_subscription(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> SubscriptionResponse:
    try:
        sub = await factory.subscription().cancel_subscription(current_user.id)
        return SubscriptionResponse.model_validate(sub)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc
