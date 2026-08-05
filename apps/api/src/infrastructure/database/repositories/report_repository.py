import json
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities.health_report import HealthReport
from src.domain.entities.notification import Notification
from src.infrastructure.database.models import HealthReportModel, NotificationModel


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_user(self, user_id: UUID, unread_only: bool = False) -> list[Notification]:
        query = select(NotificationModel).where(NotificationModel.user_id == user_id).order_by(
            NotificationModel.created_at.desc()
        )
        if unread_only:
            query = query.where(NotificationModel.is_read == False)  # noqa: E712
        result = await self._session.execute(query)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def create(self, notification: Notification) -> Notification:
        model = NotificationModel(
            id=notification.id,
            user_id=notification.user_id,
            title=notification.title,
            body=notification.body,
            notification_type=notification.notification_type,
            is_read=notification.is_read,
            metadata_json=json.dumps(notification.metadata) if notification.metadata else None,
            sent_at=notification.sent_at,
            created_at=notification.created_at,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def mark_read(self, notification_id: UUID) -> Notification | None:
        result = await self._session.execute(
            select(NotificationModel).where(NotificationModel.id == notification_id)
        )
        model = result.scalar_one_or_none()
        if not model:
            return None
        model.is_read = True
        await self._session.flush()
        return self._to_entity(model)

    def _to_entity(self, model: NotificationModel) -> Notification:
        metadata = json.loads(model.metadata_json) if model.metadata_json else None
        return Notification(
            id=model.id,
            user_id=model.user_id,
            title=model.title,
            body=model.body,
            notification_type=model.notification_type,
            is_read=model.is_read,
            metadata=metadata,
            sent_at=model.sent_at,
            created_at=model.created_at,
        )


class HealthReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_user(
        self, user_id: UUID, report_type: str | None = None, limit: int = 20
    ) -> list[HealthReport]:
        query = (
            select(HealthReportModel)
            .where(HealthReportModel.user_id == user_id)
            .order_by(HealthReportModel.created_at.desc())
            .limit(limit)
        )
        if report_type:
            query = query.where(HealthReportModel.report_type == report_type)
        result = await self._session.execute(query)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def get_by_id(self, report_id: UUID) -> HealthReport | None:
        result = await self._session.execute(
            select(HealthReportModel).where(HealthReportModel.id == report_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def create(self, report: HealthReport) -> HealthReport:
        model = HealthReportModel(
            id=report.id,
            user_id=report.user_id,
            report_type=report.report_type,
            period_start=report.period_start,
            period_end=report.period_end,
            summary=report.summary,
            metrics_json=json.dumps(report.metrics) if report.metrics else None,
            recommendations_json=json.dumps(report.recommendations) if report.recommendations else None,
            score=report.score,
            created_at=report.created_at,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    def _to_entity(self, model: HealthReportModel) -> HealthReport:
        metrics = json.loads(model.metrics_json) if model.metrics_json else None
        recommendations = (
            json.loads(model.recommendations_json) if model.recommendations_json else None
        )
        return HealthReport(
            id=model.id,
            user_id=model.user_id,
            report_type=model.report_type,
            period_start=model.period_start,
            period_end=model.period_end,
            summary=model.summary,
            metrics=metrics,
            recommendations=recommendations,
            score=model.score,
            created_at=model.created_at,
        )
