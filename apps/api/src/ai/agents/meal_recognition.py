from __future__ import annotations

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from src.infrastructure.ai.llm_factory import build_chat_model
from pydantic import BaseModel, Field

from src.config.settings import settings

logger = structlog.get_logger(__name__)


class FoodEstimate(BaseModel):
    name: str
    quantity_g: float = 100.0
    calories: float
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0
    confidence: float = Field(ge=0.0, le=1.0, default=0.7)


class MealEstimate(BaseModel):
    foods: list[FoodEstimate]
    total_calories: float
    total_protein_g: float
    total_carbs_g: float
    total_fat_g: float
    notes: str | None = None


class MealRecognitionAgent:
    """Estimate meal nutrition from text descriptions or image captions."""

    def __init__(
        self,
        *,
        model: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self._llm = build_chat_model(settings, temperature=0.2, model=model)
        if api_key:
            self._llm.openai_api_key = api_key
        self._llm = self._llm.with_structured_output(MealEstimate)

    async def from_description(self, description: str) -> MealEstimate:
        return await self._llm.ainvoke(
            [
                SystemMessage(
                    content=(
                        "Estimate foods, portions, calories, and macros from the meal description. "
                        "Be conservative and include confidence per food item."
                    )
                ),
                HumanMessage(content=description),
            ]
        )

    async def from_image_description(self, image_description: str) -> MealEstimate:
        return await self._llm.ainvoke(
            [
                SystemMessage(
                    content=(
                        "You receive a visual description of a meal. Infer foods, portions, "
                        "calories, and macros. Include confidence scores."
                    )
                ),
                HumanMessage(content=image_description),
            ]
        )
