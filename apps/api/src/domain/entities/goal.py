from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class Goal(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    description: str | None = None
    goal_type: str
    target_value: float | None = None
    current_value: float = 0.0
    unit: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    status: str = "active"
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
