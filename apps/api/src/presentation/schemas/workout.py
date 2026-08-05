from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class WorkoutExerciseSchema(BaseModel):
    id: UUID | None = None
    name: str
    sets: int | None = None
    reps: int | None = None
    duration_seconds: int | None = None
    weight_kg: float | None = None
    calories_burned: float | None = None
    notes: str | None = None

    model_config = {"from_attributes": True}


class WorkoutResponse(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    workout_type: str
    duration_minutes: int | None = None
    calories_burned: float | None = None
    notes: str | None = None
    started_at: datetime
    ended_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    exercises: list[WorkoutExerciseSchema] = []

    model_config = {"from_attributes": True}


class CreateWorkoutRequest(BaseModel):
    name: str
    workout_type: str
    duration_minutes: int | None = None
    calories_burned: float | None = None
    notes: str | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    exercises: list[WorkoutExerciseSchema] = []


class WorkoutRecommendationResponse(BaseModel):
    name: str
    type: str
    duration_minutes: int
    description: str
