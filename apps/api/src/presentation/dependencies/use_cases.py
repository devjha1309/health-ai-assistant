from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from src.application.use_cases.auth_use_cases import AuthUseCases
from src.application.use_cases.chat_use_cases import ChatUseCases
from src.application.use_cases.dashboard_use_cases import DashboardUseCases
from src.application.use_cases.diet_use_cases import DietUseCases
from src.application.use_cases.goal_use_cases import GoalUseCases
from src.application.use_cases.meal_use_cases import MealUseCases
from src.application.use_cases.notification_use_cases import NotificationUseCases
from src.application.use_cases.rag_use_cases import RAGUseCases
from src.application.use_cases.report_use_cases import ReportUseCases
from src.application.use_cases.subscription_use_cases import SubscriptionUseCases
from src.application.use_cases.tracking_use_cases import TrackingUseCases
from src.application.use_cases.user_use_cases import UserUseCases
from src.application.use_cases.workout_use_cases import WorkoutUseCases
from src.config.container import Container
from src.infrastructure.database.repositories.conversation_repository import (
    SQLAlchemyConversationRepository,
)
from src.infrastructure.database.repositories.goal_repository import SQLAlchemyGoalRepository
from src.infrastructure.database.repositories.meal_repository import SQLAlchemyMealRepository
from src.infrastructure.database.repositories.report_repository import (
    HealthReportRepository,
    NotificationRepository,
)
from src.infrastructure.database.repositories.subscription_repository import (
    SQLAlchemySubscriptionRepository,
)
from src.infrastructure.database.repositories.tracking_repository import SQLAlchemyTrackingRepository
from src.infrastructure.database.repositories.user_repository import SQLAlchemyUserRepository


class UseCaseFactory:
    def __init__(self, session: AsyncSession, container: Container) -> None:
        self._session = session
        self._container = container
        self._user_repo = SQLAlchemyUserRepository(session)
        self._meal_repo = SQLAlchemyMealRepository(session)
        self._goal_repo = SQLAlchemyGoalRepository(session)
        self._tracking_repo = SQLAlchemyTrackingRepository(session)
        self._conversation_repo = SQLAlchemyConversationRepository(session)
        self._subscription_repo = SQLAlchemySubscriptionRepository(session)
        self._notification_repo = NotificationRepository(session)
        self._health_report_repo = HealthReportRepository(session)

    def auth(self) -> AuthUseCases:
        return AuthUseCases(self._user_repo, self._container.jwt_service())

    def user(self) -> UserUseCases:
        return UserUseCases(self._user_repo)

    def meal(self) -> MealUseCases:
        return MealUseCases(self._meal_repo, self._container.llm_provider())

    def tracking(self) -> TrackingUseCases:
        return TrackingUseCases(self._tracking_repo)

    def goal(self) -> GoalUseCases:
        return GoalUseCases(self._goal_repo)

    def _safe_health_coach_graph(self) -> object | None:
        try:
            return self._container.health_coach_graph()
        except ImportError:
            return None

    def _safe_nutrition_coach_agent(self) -> object | None:
        try:
            return self._container.nutrition_coach_agent()
        except ImportError:
            return None

    def _safe_rag_pipeline(self) -> object | None:
        try:
            return self._container.rag_pipeline()
        except ImportError:
            return None

    def chat(self) -> ChatUseCases:
        return ChatUseCases(
            self._conversation_repo,
            self._safe_health_coach_graph(),
            meal_use_cases=self.meal(),
            llm_provider=self._container.llm_provider(),
        )

    def diet(self) -> DietUseCases:
        return DietUseCases(self._safe_nutrition_coach_agent())

    def rag(self) -> RAGUseCases:
        return RAGUseCases(
            self._safe_rag_pipeline(),
            self._container.vector_store(),
            self._container.llm_provider(),
        )

    def report(self) -> ReportUseCases:
        return ReportUseCases(
            self._meal_repo,
            self._tracking_repo,
            self._goal_repo,
            self._health_report_repo,
        )

    def subscription(self) -> SubscriptionUseCases:
        return SubscriptionUseCases(self._subscription_repo)

    def notification(self) -> NotificationUseCases:
        return NotificationUseCases(self._notification_repo)

    def dashboard(self) -> DashboardUseCases:
        return DashboardUseCases(self._meal_repo, self._tracking_repo, self._goal_repo)

    def workout(self) -> WorkoutUseCases:
        return WorkoutUseCases(self.tracking(), self._container.llm_provider())


@asynccontextmanager
async def get_use_cases(
    session: AsyncSession, container: Container
) -> AsyncGenerator[UseCaseFactory, None]:
    yield UseCaseFactory(session, container)
