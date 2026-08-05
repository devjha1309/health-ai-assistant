from __future__ import annotations

from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.ai.tools.deps import ToolDependencies


class GenerateDietPlanInput(BaseModel):
    calorie_target: int = Field(gt=800, le=6000)
    diet_type: str = Field(default="balanced", description="balanced, high_protein, low_carb, mediterranean")
    restrictions: list[str] = Field(default_factory=list)
    meals_per_day: int = Field(default=3, ge=2, le=6)


class AdjustMacrosInput(BaseModel):
    protein_g: float = Field(ge=0)
    carbs_g: float = Field(ge=0)
    fat_g: float = Field(ge=0)


def create_diet_tools(deps: ToolDependencies) -> list[StructuredTool]:
    async def generate_diet_plan(
        calorie_target: int,
        diet_type: str = "balanced",
        restrictions: list[str] | None = None,
        meals_per_day: int = 3,
    ) -> dict[str, Any]:
        """Generate a personalized diet plan."""
        preferences = {
            "calorie_target": calorie_target,
            "diet_type": diet_type,
            "restrictions": restrictions or [],
            "meals_per_day": meals_per_day,
        }
        return await deps.diet_service.generate_diet_plan(user_id=deps.user_id, preferences=preferences)

    async def adjust_macros(protein_g: float, carbs_g: float, fat_g: float) -> dict[str, Any]:
        """Adjust the user's macro targets."""
        return await deps.diet_service.adjust_macros(
            user_id=deps.user_id,
            target_macros={"protein_g": protein_g, "carbs_g": carbs_g, "fat_g": fat_g},
        )

    return [
        StructuredTool.from_function(
            coroutine=generate_diet_plan,
            name="generate_diet_plan",
            description="Create a diet plan based on calorie target and preferences.",
            args_schema=GenerateDietPlanInput,
        ),
        StructuredTool.from_function(
            coroutine=adjust_macros,
            name="adjust_macros",
            description="Update daily macro targets.",
            args_schema=AdjustMacrosInput,
        ),
    ]
