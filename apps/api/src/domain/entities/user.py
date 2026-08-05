from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class User(BaseModel):
    id: UUID
    email: EmailStr
    hashed_password: str | None = None
    full_name: str | None = None
    avatar_url: str | None = None
    is_active: bool = True
    is_verified: bool = False
    height_cm: float | None = None
    weight_kg: float | None = None
    birth_date: datetime | None = None
    gender: str | None = None
    activity_level: str | None = None
    daily_calorie_target: int | None = None
    daily_water_target_ml: int | None = None
    daily_step_target: int | None = None
    timezone: str = "UTC"
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
