from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class SubscriptionResponse(BaseModel):
    id: UUID
    user_id: UUID
    plan: str
    status: str
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    cancel_at_period_end: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SubscribeRequest(BaseModel):
    plan: str


class UpdateSubscriptionRequest(BaseModel):
    plan: str | None = None
    cancel_at_period_end: bool | None = None


class PlanInfoResponse(BaseModel):
    name: str
    price_monthly: float
    features: list[str]
