from __future__ import annotations

from datetime import date
from typing import Any, TypedDict
from uuid import UUID

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from src.infrastructure.ai.llm_factory import build_chat_model
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from src.ai.tools.deps import ReportService
from src.config.settings import settings

logger = structlog.get_logger(__name__)


class WeeklyReportState(TypedDict, total=False):
    user_id: str
    week_start: str
    report_data: dict[str, Any]
    report: str


def build_weekly_report_graph(
    *,
    report_service: ReportService,
    checkpointer: MemorySaver | None = None,
) -> Any:
    llm = build_chat_model(settings, temperature=0.2)

    async def fetch_report(state: WeeklyReportState) -> dict[str, Any]:
        user_id = UUID(state["user_id"])
        week_start = date.fromisoformat(state["week_start"]) if state.get("week_start") else None
        report = await report_service.weekly_report(user_id=user_id, week_start=week_start)
        return {"report_data": report}

    async def generate_report(state: WeeklyReportState) -> dict[str, Any]:
        response = await llm.ainvoke(
            [
                SystemMessage(
                    content=(
                        "Create a weekly health report with sections: Overview, Nutrition, "
                        "Activity, Goals Progress, and Next Week Focus. Be specific and supportive."
                    )
                ),
                HumanMessage(content=str(state.get("report_data", {}))),
            ]
        )
        return {"report": str(response.content)}

    graph = StateGraph(WeeklyReportState)
    graph.add_node("fetch_report", fetch_report)
    graph.add_node("generate_report", generate_report)
    graph.set_entry_point("fetch_report")
    graph.add_edge("fetch_report", "generate_report")
    graph.add_edge("generate_report", END)
    return graph.compile(checkpointer=checkpointer or MemorySaver())
