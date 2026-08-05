from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class GoalResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    description: str | None = None
    goal_type: str
    target_value: float | None = None
    current_value: float
    unit: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CreateGoalRequest(BaseModel):
    title: str
    description: str | None = None
    goal_type: str
    target_value: float | None = None
    unit: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None


class UpdateGoalRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    target_value: float | None = None
    current_value: float | None = None
    unit: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    status: str | None = None
