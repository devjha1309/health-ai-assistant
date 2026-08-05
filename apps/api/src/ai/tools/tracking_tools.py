from __future__ import annotations

from datetime import date
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.ai.tools.deps import ToolDependencies


class LogWaterInput(BaseModel):
    amount_ml: float = Field(gt=0, description="Water intake in milliliters")


class LogStepsInput(BaseModel):
    steps: int = Field(ge=0, description="Step count to add")


class LogWeightInput(BaseModel):
    weight_kg: float = Field(gt=0, description="Body weight in kilograms")


class GetTodayStatsInput(BaseModel):
    day: date | None = Field(default=None, description="Optional date override (YYYY-MM-DD)")


def create_tracking_tools(deps: ToolDependencies) -> list[StructuredTool]:
    async def log_water(amount_ml: float) -> dict[str, Any]:
        """Log water intake in milliliters."""
        return await deps.tracking_service.log_water(user_id=deps.user_id, amount_ml=amount_ml)

    async def log_steps(steps: int) -> dict[str, Any]:
        """Log step count."""
        return await deps.tracking_service.log_steps(user_id=deps.user_id, steps=steps)

    async def log_weight(weight_kg: float) -> dict[str, Any]:
        """Log body weight in kilograms."""
        return await deps.tracking_service.log_weight(user_id=deps.user_id, weight_kg=weight_kg)

    async def get_today_stats(day: date | None = None) -> dict[str, Any]:
        """Get today's tracking summary including water, steps, and weight."""
        stats = await deps.tracking_service.get_today_stats(user_id=deps.user_id, day=day)
        return {
            "water_ml": stats.water_ml,
            "steps": stats.steps,
            "weight_kg": stats.weight_kg,
            "calories_consumed": stats.calories_consumed,
            "calories_burned": stats.calories_burned,
        }

    return [
        StructuredTool.from_function(
            coroutine=log_water,
            name="log_water",
            description="Record water intake.",
            args_schema=LogWaterInput,
        ),
        StructuredTool.from_function(
            coroutine=log_steps,
            name="log_steps",
            description="Record step count.",
            args_schema=LogStepsInput,
        ),
        StructuredTool.from_function(
            coroutine=log_weight,
            name="log_weight",
            description="Record body weight.",
            args_schema=LogWeightInput,
        ),
        StructuredTool.from_function(
            coroutine=get_today_stats,
            name="get_today_stats",
            description="Fetch daily tracking stats.",
            args_schema=GetTodayStatsInput,
        ),
    ]
