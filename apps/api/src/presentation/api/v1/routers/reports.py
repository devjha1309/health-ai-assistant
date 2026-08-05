from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundError
from src.domain.entities.user import User
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.report import (
    DailySummaryResponse,
    HealthReportResponse,
    WeeklyReportResponse,
)

router = APIRouter(prefix="/reports", tags=["reports"])


def _get_factory(
    session: Annotated[AsyncSession, Depends(get_session)],
    container: Annotated[object, Depends(get_container)],
) -> UseCaseFactory:
    return UseCaseFactory(session, container)


@router.get("/daily", response_model=DailySummaryResponse)
async def daily_summary(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    date: datetime | None = None,
) -> DailySummaryResponse:
    summary = await factory.report().daily_summary(current_user, date)
    return DailySummaryResponse(**summary.model_dump())


@router.get("/weekly", response_model=WeeklyReportResponse)
async def weekly_report(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> WeeklyReportResponse:
    report = await factory.report().weekly_report(current_user)
    return WeeklyReportResponse(**report.model_dump())


@router.get("/health", response_model=list[HealthReportResponse])
async def list_health_reports(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    report_type: str | None = None,
) -> list[HealthReportResponse]:
    reports = await factory.report().list_health_reports(current_user.id, report_type)
    return [HealthReportResponse.model_validate(r) for r in reports]


@router.get("/health/{report_id}", response_model=HealthReportResponse)
async def get_health_report(
    report_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> HealthReportResponse:
    try:
        report = await factory.report().get_health_report(report_id, current_user.id)
        return HealthReportResponse.model_validate(report)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc


@router.post("/health/generate", response_model=HealthReportResponse, status_code=status.HTTP_201_CREATED)
async def generate_health_report(
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> HealthReportResponse:
    report = await factory.report().create_health_report_from_weekly(current_user)
    return HealthReportResponse.model_validate(report)
