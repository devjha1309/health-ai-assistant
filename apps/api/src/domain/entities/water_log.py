from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class WaterLog(BaseModel):
    id: UUID
    user_id: UUID
    amount_ml: int
    logged_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}
