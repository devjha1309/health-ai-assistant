from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class Notification(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    body: str
    notification_type: str
    is_read: bool = False
    metadata: dict | None = None
    sent_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
