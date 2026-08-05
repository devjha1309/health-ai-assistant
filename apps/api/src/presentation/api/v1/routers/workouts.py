from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.tracking_dto import CreateWorkoutDTO, WorkoutExerciseDTO
from src.core.exceptions import NotFoundError
from src.domain.entities.user import User
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.workout import (
    CreateWorkoutRequest,
    WorkoutRecommendationResponse,
    WorkoutResponse,
)

router = APIRouter(prefix="/workouts", tags=["workouts"])


def _get_factory(
    session: Annotated[AsyncSession, Depends(get_session)],
    container: Annotated[object, Depends(get_container)],
) -> UseCaseFactory:
    return UseCaseFactory(session, container)


@router.get("/recommendations", response_model=list[WorkoutRecommendationResponse])
async def get_recommendations(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> list[WorkoutRecommendationResponse]:
    recs = await factory.workout().get_recommendations(current_user)
    return [WorkoutRecommendationResponse(**r) for r in recs]


@router.get("", response_model=list[WorkoutResponse])
async def list_workouts(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(default=50, le=100),
) -> list[WorkoutResponse]:
    workouts = await factory.workout().list_workouts(
        current_user.id, start=start, end=end, limit=limit
    )
    return [WorkoutResponse.model_validate(w) for w in workouts]


@router.get("/{workout_id}", response_model=WorkoutResponse)
async def get_workout(
    workout_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> WorkoutResponse:
    try:
        workout = await factory.workout().get_workout(workout_id, current_user.id)
        return WorkoutResponse.model_validate(workout)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc


@router.post("", response_model=WorkoutResponse, status_code=status.HTTP_201_CREATED)
async def log_workout(
    body: CreateWorkoutRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> WorkoutResponse:
    dto = CreateWorkoutDTO(
        name=body.name,
        workout_type=body.workout_type,
        duration_minutes=body.duration_minutes,
        calories_burned=body.calories_burned,
        notes=body.notes,
        started_at=body.started_at,
        ended_at=body.ended_at,
        exercises=[WorkoutExerciseDTO(**e.model_dump(exclude={"id"})) for e in body.exercises],
    )
    workout = await factory.workout().log_workout(current_user.id, dto)
    return WorkoutResponse.model_validate(workout)


@router.delete("/{workout_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workout(
    workout_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> None:
    try:
        await factory.workout().delete_workout(workout_id, current_user.id)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc
