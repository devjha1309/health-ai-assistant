from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.domain.entities.step_log import StepLog
from src.domain.entities.water_log import WaterLog
from src.domain.entities.weight_log import WeightLog
from src.domain.entities.workout import Workout, WorkoutExercise
from src.domain.interfaces.tracking_repository import TrackingRepository
from src.infrastructure.database.models import (
    StepLogModel,
    WaterLogModel,
    WeightLogModel,
    WorkoutExerciseModel,
    WorkoutModel,
)


class SQLAlchemyTrackingRepository(TrackingRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_water_log(self, log: WaterLog) -> WaterLog:
        model = WaterLogModel(
            id=log.id,
            user_id=log.user_id,
            amount_ml=log.amount_ml,
            logged_at=log.logged_at,
            created_at=log.created_at,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return WaterLog.model_validate(model)

    async def list_water_logs(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[WaterLog]:
        query = select(WaterLogModel).where(WaterLogModel.user_id == user_id).order_by(
            WaterLogModel.logged_at.desc()
        )
        if start:
            query = query.where(WaterLogModel.logged_at >= start)
        if end:
            query = query.where(WaterLogModel.logged_at <= end)
        result = await self._session.execute(query)
        return [WaterLog.model_validate(m) for m in result.scalars().all()]

    async def create_step_log(self, log: StepLog) -> StepLog:
        model = StepLogModel(
            id=log.id,
            user_id=log.user_id,
            steps=log.steps,
            distance_m=log.distance_m,
            logged_at=log.logged_at,
            created_at=log.created_at,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return StepLog.model_validate(model)

    async def list_step_logs(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[StepLog]:
        query = select(StepLogModel).where(StepLogModel.user_id == user_id).order_by(
            StepLogModel.logged_at.desc()
        )
        if start:
            query = query.where(StepLogModel.logged_at >= start)
        if end:
            query = query.where(StepLogModel.logged_at <= end)
        result = await self._session.execute(query)
        return [StepLog.model_validate(m) for m in result.scalars().all()]

    async def create_weight_log(self, log: WeightLog) -> WeightLog:
        model = WeightLogModel(
            id=log.id,
            user_id=log.user_id,
            weight_kg=log.weight_kg,
            body_fat_pct=log.body_fat_pct,
            notes=log.notes,
            logged_at=log.logged_at,
            created_at=log.created_at,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return WeightLog.model_validate(model)

    async def list_weight_logs(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[WeightLog]:
        query = select(WeightLogModel).where(WeightLogModel.user_id == user_id).order_by(
            WeightLogModel.logged_at.desc()
        )
        if start:
            query = query.where(WeightLogModel.logged_at >= start)
        if end:
            query = query.where(WeightLogModel.logged_at <= end)
        result = await self._session.execute(query)
        return [WeightLog.model_validate(m) for m in result.scalars().all()]

    def _workout_to_entity(self, model: WorkoutModel) -> Workout:
        workout = Workout.model_validate(model)
        workout.exercises = [WorkoutExercise.model_validate(e) for e in model.exercises]
        return workout

    async def create_workout(self, workout: Workout, exercises: list[WorkoutExercise]) -> Workout:
        model = WorkoutModel(
            id=workout.id,
            user_id=workout.user_id,
            name=workout.name,
            workout_type=workout.workout_type,
            duration_minutes=workout.duration_minutes,
            calories_burned=workout.calories_burned,
            notes=workout.notes,
            started_at=workout.started_at,
            ended_at=workout.ended_at,
        )
        for ex in exercises:
            model.exercises.append(
                WorkoutExerciseModel(
                    id=ex.id,
                    workout_id=workout.id,
                    name=ex.name,
                    sets=ex.sets,
                    reps=ex.reps,
                    duration_seconds=ex.duration_seconds,
                    weight_kg=ex.weight_kg,
                    calories_burned=ex.calories_burned,
                    notes=ex.notes,
                    created_at=ex.created_at,
                )
            )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model, ["exercises"])
        return self._workout_to_entity(model)

    async def list_workouts(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 50,
    ) -> list[Workout]:
        query = (
            select(WorkoutModel)
            .options(selectinload(WorkoutModel.exercises))
            .where(WorkoutModel.user_id == user_id)
            .order_by(WorkoutModel.started_at.desc())
            .limit(limit)
        )
        if start:
            query = query.where(WorkoutModel.started_at >= start)
        if end:
            query = query.where(WorkoutModel.started_at <= end)
        result = await self._session.execute(query)
        return [self._workout_to_entity(m) for m in result.scalars().all()]

    async def get_workout(self, workout_id: UUID) -> Workout | None:
        result = await self._session.execute(
            select(WorkoutModel)
            .options(selectinload(WorkoutModel.exercises))
            .where(WorkoutModel.id == workout_id)
        )
        model = result.scalar_one_or_none()
        return self._workout_to_entity(model) if model else None

    async def delete_workout(self, workout_id: UUID) -> bool:
        result = await self._session.execute(
            select(WorkoutModel).where(WorkoutModel.id == workout_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return False
        await self._session.delete(model)
        await self._session.flush()
        return True
