from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class WaterLogResponse(BaseModel):
    id: UUID
    user_id: UUID
    amount_ml: int
    logged_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateWaterLogRequest(BaseModel):
    amount_ml: int
    logged_at: datetime | None = None


class StepLogResponse(BaseModel):
    id: UUID
    user_id: UUID
    steps: int
    distance_m: float | None = None
    logged_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateStepLogRequest(BaseModel):
    steps: int
    distance_m: float | None = None
    logged_at: datetime | None = None


class WeightLogResponse(BaseModel):
    id: UUID
    user_id: UUID
    weight_kg: float
    body_fat_pct: float | None = None
    notes: str | None = None
    logged_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateWeightLogRequest(BaseModel):
    weight_kg: float
    body_fat_pct: float | None = None
    notes: str | None = None
    logged_at: datetime | None = None
