from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dto.diet_dto import DietPlanRequestDTO
from src.domain.entities.user import User
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.diet import DietPlanRequest, DietPlanResponse

router = APIRouter(prefix="/diet", tags=["diet"])


def _get_factory(
    session: Annotated[AsyncSession, Depends(get_session)],
    container: Annotated[object, Depends(get_container)],
) -> UseCaseFactory:
    return UseCaseFactory(session, container)


@router.post("/plan", response_model=DietPlanResponse)
async def generate_diet_plan(
    body: DietPlanRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> DietPlanResponse:
    plan = await factory.diet().generate_diet_plan(
        current_user, DietPlanRequestDTO(**body.model_dump())
    )
    return DietPlanResponse(**plan.model_dump())
