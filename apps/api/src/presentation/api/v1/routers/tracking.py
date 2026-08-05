from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.tracking_dto import (
    CreateStepLogDTO,
    CreateWaterLogDTO,
    CreateWeightLogDTO,
)
from src.domain.entities.user import User
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.tracking import (
    CreateStepLogRequest,
    CreateWaterLogRequest,
    CreateWeightLogRequest,
    StepLogResponse,
    WaterLogResponse,
    WeightLogResponse,
)

router = APIRouter(prefix="/tracking", tags=["tracking"])


def _get_factory(
    session: Annotated[AsyncSession, Depends(get_session)],
    container: Annotated[object, Depends(get_container)],
) -> UseCaseFactory:
    return UseCaseFactory(session, container)


@router.post("/water", response_model=WaterLogResponse, status_code=status.HTTP_201_CREATED)
async def log_water(
    body: CreateWaterLogRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> WaterLogResponse:
    log = await factory.tracking().log_water(
        current_user.id, CreateWaterLogDTO(**body.model_dump())
    )
    return WaterLogResponse.model_validate(log)


@router.get("/water", response_model=list[WaterLogResponse])
async def list_water(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[WaterLogResponse]:
    logs = await factory.tracking().list_water(current_user.id, start, end)
    return [WaterLogResponse.model_validate(l) for l in logs]


@router.post("/steps", response_model=StepLogResponse, status_code=status.HTTP_201_CREATED)
async def log_steps(
    body: CreateStepLogRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> StepLogResponse:
    log = await factory.tracking().log_steps(
        current_user.id, CreateStepLogDTO(**body.model_dump())
    )
    return StepLogResponse.model_validate(log)


@router.get("/steps", response_model=list[StepLogResponse])
async def list_steps(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[StepLogResponse]:
    logs = await factory.tracking().list_steps(current_user.id, start, end)
    return [StepLogResponse.model_validate(l) for l in logs]


@router.post("/weight", response_model=WeightLogResponse, status_code=status.HTTP_201_CREATED)
async def log_weight(
    body: CreateWeightLogRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> WeightLogResponse:
    log = await factory.tracking().log_weight(
        current_user.id, CreateWeightLogDTO(**body.model_dump())
    )
    return WeightLogResponse.model_validate(log)


@router.get("/weight", response_model=list[WeightLogResponse])
async def list_weight(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[WeightLogResponse]:
    logs = await factory.tracking().list_weight(current_user.id, start, end)
    return [WeightLogResponse.model_validate(l) for l in logs]
