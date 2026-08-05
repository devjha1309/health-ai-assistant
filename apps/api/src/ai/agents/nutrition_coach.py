from __future__ import annotations

from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from src.infrastructure.ai.llm_factory import build_chat_model
from pydantic import BaseModel, Field

from src.ai.tools.deps import ToolDependencies
from src.ai.tools.diet_tools import create_diet_tools
from src.ai.tools.goal_tools import create_goal_tools
from src.ai.tools.meal_tools import create_meal_tools
from src.ai.tools.report_tools import create_report_tools
from src.ai.tools.tracking_tools import create_tracking_tools
from src.config.settings import Settings, settings
from src.domain.interfaces.llm_provider import LLMProvider

logger = structlog.get_logger(__name__)


class NutritionCoachResponse(BaseModel):
    answer: str
    recommendations: list[str] = Field(default_factory=list)
    follow_up_questions: list[str] = Field(default_factory=list)
    tool_calls_made: list[str] = Field(default_factory=list)


class NutritionCoachAgent:
    """Nutrition coaching agent with tool use and optional structured output."""

    def __init__(
        self,
        deps: ToolDependencies | None = None,
        *,
        llm_provider: LLMProvider | None = None,
        app_settings: Settings | None = None,
        model: str | None = None,
        api_key: str | None = None,
        use_structured_output: bool = True,
    ) -> None:
        self._deps = deps
        self._llm_provider = llm_provider
        self._settings = app_settings or settings
        self._use_structured_output = use_structured_output
        self._tools = []
        if deps is not None:
            self._tools = (
                create_meal_tools(deps)
                + create_tracking_tools(deps)
                + create_diet_tools(deps)
                + create_goal_tools(deps)
                + create_report_tools(deps)
            )
        self._llm = build_chat_model(
            self._settings, temperature=0.2, model=model
        )
        if api_key:
            self._llm.openai_api_key = api_key
        if self._tools:
            self._llm = self._llm.bind_tools(self._tools)

    async def generate_plan(
        self,
        *,
        user_id: str,
        goal: str,
        dietary_restrictions: list[str] | None = None,
        calorie_target: int = 2000,
        days: int = 7,
        user_profile: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        restrictions = ", ".join(dietary_restrictions or []) or "none"
        profile = user_profile or {}
        prompt = (
            f"Create a {days}-day diet plan for goal '{goal}' with {calorie_target} kcal/day. "
            f"Dietary restrictions: {restrictions}. User profile: {profile}"
        )

        if self._llm_provider is not None:
            content = await self._llm_provider.structured_output(
                prompt=prompt,
                schema={
                    "plan_name": "string",
                    "days": "array",
                    "notes": "string",
                },
                system=(
                    "You are a registered-dietitian-style planner. Return JSON with keys: "
                    "plan_name (string), days (array of day objects with meals and macros), "
                    "notes (string)."
                ),
            )
            return content

        response = await self._llm.ainvoke(
            [
                SystemMessage(
                    content=(
                        "Return JSON with keys plan_name, days (array), notes for a personalized diet plan."
                    )
                ),
                HumanMessage(content=prompt),
            ]
        )
        import json
        import re

        match = re.search(r"\{.*\}", str(response.content), flags=re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return {
            "plan_name": f"{goal.title()} Plan",
            "days": [],
            "notes": str(response.content),
        }

    async def run(
        self,
        *,
        user_message: str,
        context: str = "",
        memories: str = "",
    ) -> NutritionCoachResponse | dict[str, Any]:
        system_prompt = (
            "You are an evidence-based nutrition coach. Use tools when the user wants to log data "
            "or generate plans. Ground nutrition advice in provided context when available."
        )
        if context:
            system_prompt += f"\n\nRetrieved knowledge:\n{context}"
        if memories:
            system_prompt += f"\n\nUser memory:\n{memories}"

        response = await self._llm.ainvoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_message),
            ]
        )

        tool_calls = getattr(response, "tool_calls", None) or []
        if tool_calls:
            return {
                "assistant_message": response,
                "tool_calls": tool_calls,
            }

        if self._use_structured_output:
            return NutritionCoachResponse(
                answer=str(response.content),
                recommendations=[],
                follow_up_questions=[],
            )

        return {"answer": str(response.content)}

    async def execute_tool(self, tool_name: str, tool_args: dict[str, Any]) -> Any:
        tool_map = {tool.name: tool for tool in self._tools}
        tool = tool_map.get(tool_name)
        if tool is None:
            raise ValueError(f"Unknown tool: {tool_name}")
        if tool.coroutine:
            return await tool.ainvoke(tool_args)
        return tool.invoke(tool_args)
