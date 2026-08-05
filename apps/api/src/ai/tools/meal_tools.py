from __future__ import annotations

from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.ai.tools.deps import ToolDependencies


class MealFoodInput(BaseModel):
    name: str = Field(description="Food item name")
    quantity_g: float = Field(default=100.0, description="Quantity in grams")
    calories: float | None = Field(default=None, description="Calories if known")
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None


class LogMealInput(BaseModel):
    meal_type: str = Field(description="breakfast, lunch, dinner, or snack")
    foods: list[MealFoodInput]


class RecognizeMealInput(BaseModel):
    description: str = Field(description="Natural language meal description")


class LookupBarcodeInput(BaseModel):
    barcode: str = Field(description="Product barcode (EAN/UPC)")


def create_meal_tools(deps: ToolDependencies) -> list[StructuredTool]:
    async def log_meal(meal_type: str, foods: list[MealFoodInput]) -> dict[str, Any]:
        """Log a meal with one or more food items."""
        payload = [food.model_dump() for food in foods]
        result = await deps.meal_service.log_meal(
            user_id=deps.user_id,
            foods=payload,
            meal_type=meal_type,
        )
        return {
            "meal_id": result.meal_id,
            "foods": result.foods,
            "total_calories": result.total_calories,
            "macros": result.macros,
        }

    async def recognize_meal_from_description(description: str) -> dict[str, Any]:
        """Estimate foods, calories, and macros from a text description."""
        return await deps.meal_service.recognize_from_description(description=description)

    async def lookup_barcode(barcode: str) -> dict[str, Any]:
        """Look up packaged food nutrition data by barcode."""
        return await deps.meal_service.lookup_barcode(barcode=barcode)

    return [
        StructuredTool.from_function(
            coroutine=log_meal,
            name="log_meal",
            description="Log a meal with food items and nutrition details.",
            args_schema=LogMealInput,
        ),
        StructuredTool.from_function(
            coroutine=recognize_meal_from_description,
            name="recognize_meal_from_description",
            description="Parse a natural language meal description into structured nutrition.",
            args_schema=RecognizeMealInput,
        ),
        StructuredTool.from_function(
            coroutine=lookup_barcode,
            name="lookup_barcode",
            description="Fetch nutrition data for a packaged food barcode.",
            args_schema=LookupBarcodeInput,
        ),
    ]
