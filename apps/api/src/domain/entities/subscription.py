from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class Subscription(BaseModel):
    id: UUID
    user_id: UUID
    plan: str
    status: str = "active"
    stripe_customer_id: str | None = None
    stripe_subscription_id: str | None = None
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    cancel_at_period_end: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
