from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class StepLog(BaseModel):
    id: UUID
    user_id: UUID
    steps: int
    distance_m: float | None = None
    logged_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}
