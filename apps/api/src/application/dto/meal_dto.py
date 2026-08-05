from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class MealItemDTO(BaseModel):
    name: str
    quantity: float = 1.0
    unit: str = "serving"
    calories: float = 0.0
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0
    fiber_g: float = 0.0
    barcode: str | None = None


class CreateMealDTO(BaseModel):
    name: str
    meal_type: str
    notes: str | None = None
    logged_at: datetime | None = None
    items: list[MealItemDTO] = Field(default_factory=list)


class UpdateMealDTO(BaseModel):
    name: str | None = None
    meal_type: str | None = None
    notes: str | None = None
    logged_at: datetime | None = None


class VoiceLogMealDTO(BaseModel):
    transcript: str
    meal_type: str = "snack"


class BarcodeLookupDTO(BaseModel):
    barcode: str
