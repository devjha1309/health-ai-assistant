from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from src.domain.entities.step_log import StepLog
from src.domain.entities.water_log import WaterLog
from src.domain.entities.weight_log import WeightLog
from src.domain.entities.workout import Workout, WorkoutExercise


class TrackingRepository(ABC):
    @abstractmethod
    async def create_water_log(self, log: WaterLog) -> WaterLog: ...

    @abstractmethod
    async def list_water_logs(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[WaterLog]: ...

    @abstractmethod
    async def create_step_log(self, log: StepLog) -> StepLog: ...

    @abstractmethod
    async def list_step_logs(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[StepLog]: ...

    @abstractmethod
    async def create_weight_log(self, log: WeightLog) -> WeightLog: ...

    @abstractmethod
    async def list_weight_logs(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[WeightLog]: ...

    @abstractmethod
    async def create_workout(self, workout: Workout, exercises: list[WorkoutExercise]) -> Workout: ...

    @abstractmethod
    async def list_workouts(
        self,
        user_id: UUID,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 50,
    ) -> list[Workout]: ...

    @abstractmethod
    async def get_workout(self, workout_id: UUID) -> Workout | None: ...

    @abstractmethod
    async def delete_workout(self, workout_id: UUID) -> bool: ...
