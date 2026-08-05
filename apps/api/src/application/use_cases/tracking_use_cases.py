from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.application.dto.tracking_dto import (
    CreateStepLogDTO,
    CreateWaterLogDTO,
    CreateWeightLogDTO,
    CreateWorkoutDTO,
    WorkoutExerciseDTO,
)
from src.core.exceptions import NotFoundError
from src.domain.entities.step_log import StepLog
from src.domain.entities.water_log import WaterLog
from src.domain.entities.weight_log import WeightLog
from src.domain.entities.workout import Workout, WorkoutExercise
from src.domain.interfaces.tracking_repository import TrackingRepository


class TrackingUseCases:
    def __init__(self, tracking_repo: TrackingRepository) -> None:
        self._tracking_repo = tracking_repo

    async def log_water(self, user_id: UUID, dto: CreateWaterLogDTO) -> WaterLog:
        now = datetime.now(timezone.utc)
        log = WaterLog(
            id=uuid4(),
            user_id=user_id,
            amount_ml=dto.amount_ml,
            logged_at=dto.logged_at or now,
            created_at=now,
        )
        return await self._tracking_repo.create_water_log(log)

    async def list_water(
        self, user_id: UUID, start: datetime | None = None, end: datetime | None = None
    ) -> list[WaterLog]:
        return await self._tracking_repo.list_water_logs(user_id, start, end)

    async def log_steps(self, user_id: UUID, dto: CreateStepLogDTO) -> StepLog:
        now = datetime.now(timezone.utc)
        log = StepLog(
            id=uuid4(),
            user_id=user_id,
            steps=dto.steps,
            distance_m=dto.distance_m,
            logged_at=dto.logged_at or now,
            created_at=now,
        )
        return await self._tracking_repo.create_step_log(log)

    async def list_steps(
        self, user_id: UUID, start: datetime | None = None, end: datetime | None = None
    ) -> list[StepLog]:
        return await self._tracking_repo.list_step_logs(user_id, start, end)

    async def log_weight(self, user_id: UUID, dto: CreateWeightLogDTO) -> WeightLog:
        now = datetime.now(timezone.utc)
        log = WeightLog(
            id=uuid4(),
            user_id=user_id,
            weight_kg=dto.weight_kg,
            body_fat_pct=dto.body_fat_pct,
            notes=dto.notes,
            logged_at=dto.logged_at or now,
            created_at=now,
        )
        return await self._tracking_repo.create_weight_log(log)

    async def list_weight(
        self, user_id: UUID, start: datetime | None = None, end: datetime | None = None
    ) -> list[WeightLog]:
        return await self._tracking_repo.list_weight_logs(user_id, start, end)

    async def log_workout(self, user_id: UUID, dto: CreateWorkoutDTO) -> Workout:
        now = datetime.now(timezone.utc)
        workout_id = uuid4()
        exercises = self._build_exercises(workout_id, dto.exercises, now)

        workout = Workout(
            id=workout_id,
            user_id=user_id,
            name=dto.name,
            workout_type=dto.workout_type,
            duration_minutes=dto.duration_minutes,
            calories_burned=dto.calories_burned,
            notes=dto.notes,
            started_at=dto.started_at or now,
            ended_at=dto.ended_at,
            created_at=now,
            updated_at=now,
        )
        return await self._tracking_repo.create_workout(workout, exercises)

    async def list_workouts(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 50,
    ) -> list[Workout]:
        return await self._tracking_repo.list_workouts(user_id, start, end, limit)

    async def get_workout(self, workout_id: UUID, user_id: UUID) -> Workout:
        workout = await self._tracking_repo.get_workout(workout_id)
        if not workout or workout.user_id != user_id:
            raise NotFoundError("Workout", str(workout_id))
        return workout

    async def delete_workout(self, workout_id: UUID, user_id: UUID) -> bool:
        await self.get_workout(workout_id, user_id)
        return await self._tracking_repo.delete_workout(workout_id)

    def _build_exercises(
        self, workout_id: UUID, exercise_dtos: list[WorkoutExerciseDTO], now: datetime
    ) -> list[WorkoutExercise]:
        return [
            WorkoutExercise(
                id=uuid4(),
                workout_id=workout_id,
                name=ex.name,
                sets=ex.sets,
                reps=ex.reps,
                duration_seconds=ex.duration_seconds,
                weight_kg=ex.weight_kg,
                calories_burned=ex.calories_burned,
                notes=ex.notes,
                created_at=now,
            )
            for ex in exercise_dtos
        ]
