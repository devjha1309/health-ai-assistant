from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class MealItem(BaseModel):
    id: UUID
    meal_id: UUID
    name: str
    quantity: float = 1.0
    unit: str = "serving"
    calories: float = 0.0
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0
    fiber_g: float = 0.0
    barcode: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class Meal(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    meal_type: str
    notes: str | None = None
    total_calories: float = 0.0
    total_protein_g: float = 0.0
    total_carbs_g: float = 0.0
    total_fat_g: float = 0.0
    logged_at: datetime
    created_at: datetime
    updated_at: datetime
    items: list[MealItem] = []

    model_config = {"from_attributes": True}
