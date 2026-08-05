from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str | None = None
    avatar_url: str | None = None
    is_active: bool
    is_verified: bool
    height_cm: float | None = None
    weight_kg: float | None = None
    birth_date: datetime | None = None
    gender: str | None = None
    activity_level: str | None = None
    daily_calorie_target: int | None = None
    daily_water_target_ml: int | None = None
    daily_step_target: int | None = None
    timezone: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    full_name: str | None = None
    avatar_url: str | None = None
    height_cm: float | None = None
    weight_kg: float | None = None
    birth_date: datetime | None = None
    gender: str | None = None
    activity_level: str | None = None
    daily_calorie_target: int | None = None
    daily_water_target_ml: int | None = None
    daily_step_target: int | None = None
    timezone: str | None = None
