from __future__ import annotations

from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.ai.tools.deps import ToolDependencies


class RecommendWorkoutInput(BaseModel):
    goal: str = Field(description="Workout goal, e.g. strength, cardio, mobility")
    duration_minutes: int = Field(default=45, ge=10, le=180)


class LogWorkoutInput(BaseModel):
    name: str
    duration_minutes: int = Field(ge=1)
    calories_burned: float | None = None
    exercises: list[dict[str, Any]] = Field(default_factory=list)
    notes: str | None = None


def create_workout_tools(deps: ToolDependencies) -> list[StructuredTool]:
    async def recommend_workout(goal: str, duration_minutes: int = 45) -> dict[str, Any]:
        """Recommend a workout plan based on goal and available time."""
        return await deps.workout_service.recommend_workout(
            user_id=deps.user_id,
            goal=goal,
            duration_minutes=duration_minutes,
        )

    async def log_workout(
        name: str,
        duration_minutes: int,
        calories_burned: float | None = None,
        exercises: list[dict[str, Any]] | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        """Log a completed workout session."""
        payload = {
            "name": name,
            "duration_minutes": duration_minutes,
            "calories_burned": calories_burned,
            "exercises": exercises or [],
            "notes": notes,
        }
        return await deps.workout_service.log_workout(user_id=deps.user_id, workout=payload)

    return [
        StructuredTool.from_function(
            coroutine=recommend_workout,
            name="recommend_workout",
            description="Generate a personalized workout recommendation.",
            args_schema=RecommendWorkoutInput,
        ),
        StructuredTool.from_function(
            coroutine=log_workout,
            name="log_workout",
            description="Log a completed workout.",
            args_schema=LogWorkoutInput,
        ),
    ]
