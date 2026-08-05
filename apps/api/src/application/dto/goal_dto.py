from datetime import datetime

from pydantic import BaseModel


class CreateGoalDTO(BaseModel):
    title: str
    description: str | None = None
    goal_type: str
    target_value: float | None = None
    unit: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None


class UpdateGoalDTO(BaseModel):
    title: str | None = None
    description: str | None = None
    target_value: float | None = None
    current_value: float | None = None
    unit: str | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    status: str | None = None
