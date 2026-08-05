from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class MealItemSchema(BaseModel):
    id: UUID | None = None
    name: str
    quantity: float = 1.0
    unit: str = "serving"
    calories: float = 0.0
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0
    fiber_g: float = 0.0
    barcode: str | None = None

    model_config = {"from_attributes": True}


class MealResponse(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    meal_type: str
    notes: str | None = None
    total_calories: float
    total_protein_g: float
    total_carbs_g: float
    total_fat_g: float
    logged_at: datetime
    created_at: datetime
    updated_at: datetime
    items: list[MealItemSchema] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class CreateMealRequest(BaseModel):
    name: str
    meal_type: str
    notes: str | None = None
    logged_at: datetime | None = None
    items: list[MealItemSchema] = Field(default_factory=list)


class UpdateMealRequest(BaseModel):
    name: str | None = None
    meal_type: str | None = None
    notes: str | None = None
    logged_at: datetime | None = None


class VoiceLogMealRequest(BaseModel):
    transcript: str
    meal_type: str = "snack"


class RecognizeMealRequest(BaseModel):
    description: str


class MealRecognitionResponse(BaseModel):
    name: str
    calories: float
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0
    confidence: float = 0.7
    items: list[str] = Field(default_factory=list)
    notes: str | None = None


class BarcodeFoodResponse(BaseModel):
    barcode: str
    name: str
    brand: str | None = None
    calories_per_100g: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    fiber_g: float | None = None
    serving_size_g: float | None = None
