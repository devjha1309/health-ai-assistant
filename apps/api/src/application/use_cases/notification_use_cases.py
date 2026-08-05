from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.domain.entities.notification import Notification
from src.infrastructure.database.repositories.report_repository import NotificationRepository


class NotificationUseCases:
    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._notification_repo = notification_repo

    async def list_notifications(
        self, user_id: UUID, unread_only: bool = False
    ) -> list[Notification]:
        return await self._notification_repo.list_by_user(user_id, unread_only)

    async def mark_read(self, notification_id: UUID) -> Notification | None:
        return await self._notification_repo.mark_read(notification_id)

    async def create_notification(
        self,
        user_id: UUID,
        title: str,
        body: str,
        notification_type: str,
        metadata: dict | None = None,
    ) -> Notification:
        now = datetime.now(timezone.utc)
        notification = Notification(
            id=uuid4(),
            user_id=user_id,
            title=title,
            body=body,
            notification_type=notification_type,
            is_read=False,
            metadata=metadata,
            sent_at=now,
            created_at=now,
        )
        return await self._notification_repo.create(notification)
