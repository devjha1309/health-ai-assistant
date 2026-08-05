from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DailySummaryResponse(BaseModel):
    date: datetime
    calories_consumed: float
    calories_target: float | None
    water_ml: int
    water_target_ml: int | None
    steps: int
    steps_target: int | None
    workouts_count: int
    weight_kg: float | None


class WeeklyReportResponse(BaseModel):
    period_start: datetime
    period_end: datetime
    avg_calories: float
    avg_water_ml: int
    avg_steps: int
    workouts_completed: int
    weight_change_kg: float | None
    goals_progress: list[dict]
    highlights: list[str]


class HealthReportResponse(BaseModel):
    id: UUID
    user_id: UUID
    report_type: str
    period_start: datetime
    period_end: datetime
    summary: str | None = None
    metrics: dict | None = None
    recommendations: list[str] | None = None
    score: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
