from __future__ import annotations

from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.ai.tools.deps import ToolDependencies


class SetGoalInput(BaseModel):
    title: str
    goal_type: str = Field(description="weight, nutrition, fitness, hydration, steps")
    target_value: float
    unit: str
    deadline: str | None = None


class UpdateGoalProgressInput(BaseModel):
    goal_id: str
    progress: float = Field(ge=0, description="Current progress value toward the goal")


class ListGoalsInput(BaseModel):
    include_completed: bool = False


def create_goal_tools(deps: ToolDependencies) -> list[StructuredTool]:
    async def set_goal(
        title: str,
        goal_type: str,
        target_value: float,
        unit: str,
        deadline: str | None = None,
    ) -> dict[str, Any]:
        """Create a new health goal."""
        payload = {
            "title": title,
            "goal_type": goal_type,
            "target_value": target_value,
            "unit": unit,
            "deadline": deadline,
        }
        return await deps.goal_service.set_goal(user_id=deps.user_id, goal=payload)

    async def update_goal_progress(goal_id: str, progress: float) -> dict[str, Any]:
        """Update progress for an existing goal."""
        return await deps.goal_service.update_goal_progress(
            user_id=deps.user_id,
            goal_id=goal_id,
            progress=progress,
        )

    async def list_goals(include_completed: bool = False) -> list[dict[str, Any]]:
        """List the user's health goals."""
        goals = await deps.goal_service.list_goals(user_id=deps.user_id)
        if include_completed:
            return goals
        return [goal for goal in goals if not goal.get("completed")]

    return [
        StructuredTool.from_function(
            coroutine=set_goal,
            name="set_goal",
            description="Set a new health or fitness goal.",
            args_schema=SetGoalInput,
        ),
        StructuredTool.from_function(
            coroutine=update_goal_progress,
            name="update_goal_progress",
            description="Update progress on a goal.",
            args_schema=UpdateGoalProgressInput,
        ),
        StructuredTool.from_function(
            coroutine=list_goals,
            name="list_goals",
            description="List active health goals.",
            args_schema=ListGoalsInput,
        ),
    ]
