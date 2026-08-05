from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Protocol
from uuid import UUID


@dataclass(slots=True)
class MealLogResult:
    meal_id: str
    foods: list[dict[str, Any]]
    total_calories: float
    macros: dict[str, float]


@dataclass(slots=True)
class TrackingStats:
    water_ml: float
    steps: int
    weight_kg: float | None
    calories_consumed: float
    calories_burned: float


class MealService(Protocol):
    async def log_meal(self, *, user_id: UUID, foods: list[dict[str, Any]], meal_type: str) -> MealLogResult: ...
    async def recognize_from_description(self, *, description: str) -> dict[str, Any]: ...
    async def lookup_barcode(self, *, barcode: str) -> dict[str, Any]: ...


class TrackingService(Protocol):
    async def log_water(self, *, user_id: UUID, amount_ml: float) -> dict[str, Any]: ...
    async def log_steps(self, *, user_id: UUID, steps: int) -> dict[str, Any]: ...
    async def log_weight(self, *, user_id: UUID, weight_kg: float) -> dict[str, Any]: ...
    async def get_today_stats(self, *, user_id: UUID, day: date | None = None) -> TrackingStats: ...


class WorkoutService(Protocol):
    async def recommend_workout(self, *, user_id: UUID, goal: str, duration_minutes: int) -> dict[str, Any]: ...
    async def log_workout(self, *, user_id: UUID, workout: dict[str, Any]) -> dict[str, Any]: ...


class DietService(Protocol):
    async def generate_diet_plan(self, *, user_id: UUID, preferences: dict[str, Any]) -> dict[str, Any]: ...
    async def adjust_macros(self, *, user_id: UUID, target_macros: dict[str, float]) -> dict[str, Any]: ...


class GoalService(Protocol):
    async def set_goal(self, *, user_id: UUID, goal: dict[str, Any]) -> dict[str, Any]: ...
    async def update_goal_progress(self, *, user_id: UUID, goal_id: str, progress: float) -> dict[str, Any]: ...
    async def list_goals(self, *, user_id: UUID) -> list[dict[str, Any]]: ...


class ReportService(Protocol):
    async def daily_summary(self, *, user_id: UUID, day: date | None = None) -> dict[str, Any]: ...
    async def weekly_report(self, *, user_id: UUID, week_start: date | None = None) -> dict[str, Any]: ...


@dataclass(slots=True)
class ToolDependencies:
    user_id: UUID
    meal_service: MealService
    tracking_service: TrackingService
    workout_service: WorkoutService
    diet_service: DietService
    goal_service: GoalService
    report_service: ReportService
