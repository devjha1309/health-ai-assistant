from __future__ import annotations

from datetime import date
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.ai.tools.deps import ToolDependencies


class DailySummaryInput(BaseModel):
    day: date | None = Field(default=None, description="Date for the summary (YYYY-MM-DD)")


class WeeklyReportInput(BaseModel):
    week_start: date | None = Field(default=None, description="Week start date (YYYY-MM-DD)")


def create_report_tools(deps: ToolDependencies) -> list[StructuredTool]:
    async def daily_summary(day: date | None = None) -> dict[str, Any]:
        """Generate a daily health summary."""
        return await deps.report_service.daily_summary(user_id=deps.user_id, day=day)

    async def weekly_report(week_start: date | None = None) -> dict[str, Any]:
        """Generate a weekly health report."""
        return await deps.report_service.weekly_report(user_id=deps.user_id, week_start=week_start)

    return [
        StructuredTool.from_function(
            coroutine=daily_summary,
            name="daily_summary",
            description="Get a daily nutrition and activity summary.",
            args_schema=DailySummaryInput,
        ),
        StructuredTool.from_function(
            coroutine=weekly_report,
            name="weekly_report",
            description="Get a weekly health progress report.",
            args_schema=WeeklyReportInput,
        ),
    ]
