from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.application.dto.goal_dto import CreateGoalDTO, UpdateGoalDTO
from src.core.exceptions import NotFoundError
from src.domain.entities.goal import Goal
from src.domain.interfaces.goal_repository import GoalRepository


class GoalUseCases:
    def __init__(self, goal_repo: GoalRepository) -> None:
        self._goal_repo = goal_repo

    async def list_goals(self, user_id: UUID, status: str | None = None) -> list[Goal]:
        return await self._goal_repo.list_by_user(user_id, status)

    async def get_goal(self, goal_id: UUID, user_id: UUID) -> Goal:
        goal = await self._goal_repo.get_by_id(goal_id)
        if not goal or goal.user_id != user_id:
            raise NotFoundError("Goal", str(goal_id))
        return goal

    async def create_goal(self, user_id: UUID, dto: CreateGoalDTO) -> Goal:
        now = datetime.now(timezone.utc)
        goal = Goal(
            id=uuid4(),
            user_id=user_id,
            title=dto.title,
            description=dto.description,
            goal_type=dto.goal_type,
            target_value=dto.target_value,
            current_value=0.0,
            unit=dto.unit,
            start_date=dto.start_date,
            end_date=dto.end_date,
            status="active",
            created_at=now,
            updated_at=now,
        )
        return await self._goal_repo.create(goal)

    async def update_goal(self, goal_id: UUID, user_id: UUID, dto: UpdateGoalDTO) -> Goal:
        goal = await self.get_goal(goal_id, user_id)
        if dto.title is not None:
            goal.title = dto.title
        if dto.description is not None:
            goal.description = dto.description
        if dto.target_value is not None:
            goal.target_value = dto.target_value
        if dto.current_value is not None:
            goal.current_value = dto.current_value
        if dto.unit is not None:
            goal.unit = dto.unit
        if dto.start_date is not None:
            goal.start_date = dto.start_date
        if dto.end_date is not None:
            goal.end_date = dto.end_date
        if dto.status is not None:
            goal.status = dto.status
        goal.updated_at = datetime.now(timezone.utc)
        return await self._goal_repo.update(goal)

    async def delete_goal(self, goal_id: UUID, user_id: UUID) -> bool:
        await self.get_goal(goal_id, user_id)
        return await self._goal_repo.delete(goal_id)
