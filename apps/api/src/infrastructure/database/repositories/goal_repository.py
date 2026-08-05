from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.domain.entities.goal import Goal
from src.domain.interfaces.goal_repository import GoalRepository
from src.infrastructure.database.models import GoalModel


class SQLAlchemyGoalRepository(GoalRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def _to_entity(self, model: GoalModel) -> Goal:
        return Goal.model_validate(model)

    async def get_by_id(self, goal_id: UUID) -> Goal | None:
        result = await self._session.execute(select(GoalModel).where(GoalModel.id == goal_id))
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def list_by_user(self, user_id: UUID, status: str | None = None) -> list[Goal]:
        query = select(GoalModel).where(GoalModel.user_id == user_id).order_by(GoalModel.created_at.desc())
        if status:
            query = query.where(GoalModel.status == status)
        result = await self._session.execute(query)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def create(self, goal: Goal) -> Goal:
        model = GoalModel(
            id=goal.id,
            user_id=goal.user_id,
            title=goal.title,
            description=goal.description,
            goal_type=goal.goal_type,
            target_value=goal.target_value,
            current_value=goal.current_value,
            unit=goal.unit,
            start_date=goal.start_date,
            end_date=goal.end_date,
            status=goal.status,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def update(self, goal: Goal) -> Goal:
        result = await self._session.execute(select(GoalModel).where(GoalModel.id == goal.id))
        model = result.scalar_one()
        model.title = goal.title
        model.description = goal.description
        model.goal_type = goal.goal_type
        model.target_value = goal.target_value
        model.current_value = goal.current_value
        model.unit = goal.unit
        model.start_date = goal.start_date
        model.end_date = goal.end_date
        model.status = goal.status
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def delete(self, goal_id: UUID) -> bool:
        result = await self._session.execute(select(GoalModel).where(GoalModel.id == goal_id))
        model = result.scalar_one_or_none()
        if not model:
            return False
        await self._session.delete(model)
        return True
