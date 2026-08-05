import asyncio
from uuid import UUID

from src.application.use_cases.notification_use_cases import NotificationUseCases
from src.application.use_cases.report_use_cases import ReportUseCases
from src.config.container import Container
from src.infrastructure.database.repositories.goal_repository import SQLAlchemyGoalRepository
from src.infrastructure.database.repositories.meal_repository import SQLAlchemyMealRepository
from src.infrastructure.database.repositories.report_repository import (
    HealthReportRepository,
    NotificationRepository,
)
from src.infrastructure.database.repositories.tracking_repository import SQLAlchemyTrackingRepository
from src.infrastructure.database.repositories.user_repository import SQLAlchemyUserRepository
from src.infrastructure.database.session import async_session_factory
from src.workers.celery_app import celery_app


def _run_async(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


@celery_app.task(name="src.workers.tasks.ingest_document")
def ingest_document(content: str, metadata: dict | None = None) -> dict:
    container = Container()
    rag = container.rag_pipeline()
    return _run_async(rag.ingest(content, metadata or {}))


@celery_app.task(name="src.workers.tasks.generate_weekly_report")
def generate_weekly_report(user_id: str) -> dict:
    async def _generate():
        async with async_session_factory() as session:
            user_repo = SQLAlchemyUserRepository(session)
            user = await user_repo.get_by_id(UUID(user_id))
            if not user:
                return {"status": "error", "message": "User not found"}

            report_use_cases = ReportUseCases(
                SQLAlchemyMealRepository(session),
                SQLAlchemyTrackingRepository(session),
                SQLAlchemyGoalRepository(session),
                HealthReportRepository(session),
            )
            report = await report_use_cases.create_health_report_from_weekly(user)
            await session.commit()
            return {"status": "success", "report_id": str(report.id)}

    return _run_async(_generate())


@celery_app.task(name="src.workers.tasks.send_notification")
def send_notification(
    user_id: str,
    title: str,
    body: str,
    notification_type: str,
    metadata: dict | None = None,
) -> dict:
    async def _send():
        async with async_session_factory() as session:
            notification_repo = NotificationRepository(session)
            use_cases = NotificationUseCases(notification_repo)
            notification = await use_cases.create_notification(
                UUID(user_id), title, body, notification_type, metadata
            )
            await session.commit()
            return {"status": "sent", "notification_id": str(notification.id)}

    return _run_async(_send())


@celery_app.task(name="src.workers.tasks.reindex_embeddings")
def reindex_embeddings(collection_name: str | None = None) -> dict:
    container = Container()
    vector_store = container.vector_store()

    async def _reindex():
        await vector_store.ensure_collection()
        return {"status": "completed", "collection": collection_name or "default"}

    return _run_async(_reindex())


@celery_app.task(name="src.workers.tasks.batch_reindex_documents")
def batch_reindex_documents(documents: list[dict]) -> dict:
    container = Container()
    rag = container.rag_pipeline()

    async def _batch():
        results = []
        for doc in documents:
            result = await rag.ingest(doc.get("content", ""), doc.get("metadata", {}))
            results.append(result)
        return {"status": "completed", "count": len(results)}

    return _run_async(_batch())
