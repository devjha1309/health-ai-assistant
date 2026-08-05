from datetime import datetime

from pydantic import BaseModel


class CreateWaterLogDTO(BaseModel):
    amount_ml: int
    logged_at: datetime | None = None


class CreateStepLogDTO(BaseModel):
    steps: int
    distance_m: float | None = None
    logged_at: datetime | None = None


class CreateWeightLogDTO(BaseModel):
    weight_kg: float
    body_fat_pct: float | None = None
    notes: str | None = None
    logged_at: datetime | None = None


class WorkoutExerciseDTO(BaseModel):
    name: str
    sets: int | None = None
    reps: int | None = None
    duration_seconds: int | None = None
    weight_kg: float | None = None
    calories_burned: float | None = None
    notes: str | None = None


class CreateWorkoutDTO(BaseModel):
    name: str
    workout_type: str
    duration_minutes: int | None = None
    calories_burned: float | None = None
    notes: str | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    exercises: list[WorkoutExerciseDTO] = []
