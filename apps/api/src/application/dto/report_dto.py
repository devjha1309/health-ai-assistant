from datetime import datetime

from pydantic import BaseModel


class DailySummaryDTO(BaseModel):
    date: datetime
    calories_consumed: float
    calories_target: float | None
    water_ml: int
    water_target_ml: int | None
    steps: int
    steps_target: int | None
    workouts_count: int
    weight_kg: float | None


class WeeklyReportDTO(BaseModel):
    period_start: datetime
    period_end: datetime
    avg_calories: float
    avg_water_ml: int
    avg_steps: int
    workouts_completed: int
    weight_change_kg: float | None
    goals_progress: list[dict]
    highlights: list[str]
