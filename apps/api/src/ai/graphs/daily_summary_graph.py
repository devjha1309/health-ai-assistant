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


class DailySummaryState(TypedDict, total=False):
    user_id: str
    day: str
    report_data: dict[str, Any]
    summary: str


def build_daily_summary_graph(
    *,
    report_service: ReportService,
    checkpointer: MemorySaver | None = None,
) -> Any:
    llm = build_chat_model(settings, temperature=0.2)

    async def fetch_report(state: DailySummaryState) -> dict[str, Any]:
        user_id = UUID(state["user_id"])
        day_value = date.fromisoformat(state["day"]) if state.get("day") else None
        report = await report_service.daily_summary(user_id=user_id, day=day_value)
        return {"report_data": report}

    async def generate_summary(state: DailySummaryState) -> dict[str, Any]:
        response = await llm.ainvoke(
            [
                SystemMessage(
                    content=(
                        "Write a concise, encouraging daily health summary for the user. "
                        "Highlight wins, gaps, and one actionable recommendation."
                    )
                ),
                HumanMessage(content=str(state.get("report_data", {}))),
            ]
        )
        return {"summary": str(response.content)}

    graph = StateGraph(DailySummaryState)
    graph.add_node("fetch_report", fetch_report)
    graph.add_node("generate_summary", generate_summary)
    graph.set_entry_point("fetch_report")
    graph.add_edge("fetch_report", "generate_summary")
    graph.add_edge("generate_summary", END)
    return graph.compile(checkpointer=checkpointer or MemorySaver())
