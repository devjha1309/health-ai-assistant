from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class HealthReport(BaseModel):
    id: UUID
    user_id: UUID
    report_type: str
    period_start: datetime
    period_end: datetime
    summary: str | None = None
    metrics: dict | None = None
    recommendations: list[str] | None = None
    score: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
