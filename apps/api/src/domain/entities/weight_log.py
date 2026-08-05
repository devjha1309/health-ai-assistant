from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class WeightLog(BaseModel):
    id: UUID
    user_id: UUID
    weight_kg: float
    body_fat_pct: float | None = None
    notes: str | None = None
    logged_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}
