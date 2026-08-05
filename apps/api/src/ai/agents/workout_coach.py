from __future__ import annotations

from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from src.infrastructure.ai.llm_factory import build_chat_model
from pydantic import BaseModel, Field

from src.ai.tools.deps import ToolDependencies
from src.ai.tools.goal_tools import create_goal_tools
from src.ai.tools.tracking_tools import create_tracking_tools
from src.ai.tools.workout_tools import create_workout_tools
from src.config.settings import settings

logger = structlog.get_logger(__name__)


class WorkoutCoachResponse(BaseModel):
    answer: str
    recommended_exercises: list[str] = Field(default_factory=list)
    safety_notes: list[str] = Field(default_factory=list)


class WorkoutCoachAgent:
    """Workout coaching agent with training tools."""

    def __init__(
        self,
        deps: ToolDependencies,
        *,
        model: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self._deps = deps
        self._tools = (
            create_workout_tools(deps)
            + create_tracking_tools(deps)
            + create_goal_tools(deps)
        )
        self._llm = build_chat_model(settings, temperature=0.2, model=model)
        if api_key:
            self._llm.openai_api_key = api_key
        if self._tools:
            self._llm = self._llm.bind_tools(self._tools)
        structured = build_chat_model(settings, temperature=0.2, model=model)
        if api_key:
            structured.openai_api_key = api_key
        self._structured_llm = structured.with_structured_output(WorkoutCoachResponse)

    async def run(
        self,
        *,
        user_message: str,
        context: str = "",
        memories: str = "",
    ) -> WorkoutCoachResponse | dict[str, Any]:
        system_prompt = (
            "You are a certified-style fitness coach. Recommend safe, progressive workouts. "
            "Use tools to log workouts or fetch stats when requested."
        )
        if context:
            system_prompt += f"\n\nRetrieved knowledge:\n{context}"
        if memories:
            system_prompt += f"\n\nUser memory:\n{memories}"

        tool_response = await self._llm.ainvoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_message),
            ]
        )
        tool_calls = getattr(tool_response, "tool_calls", None) or []
        if tool_calls:
            return {"assistant_message": tool_response, "tool_calls": tool_calls}

        return await self._structured_llm.ainvoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_message),
            ]
        )

    async def execute_tool(self, tool_name: str, tool_args: dict[str, Any]) -> Any:
        tool_map = {tool.name: tool for tool in self._tools}
        tool = tool_map.get(tool_name)
        if tool is None:
            raise ValueError(f"Unknown tool: {tool_name}")
        if tool.coroutine:
            return await tool.ainvoke(tool_args)
        return tool.invoke(tool_args)
