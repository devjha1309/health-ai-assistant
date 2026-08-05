from dependency_injector import containers, providers

from src.config.settings import get_settings
from src.infrastructure.ai.openai_provider import OpenAILLMProvider
from src.infrastructure.auth.jwt_service import JWTService
from src.infrastructure.auth.oauth_google import GoogleOAuthService
from src.infrastructure.cache.redis_client import RedisClient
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
from src.infrastructure.database.session import async_session_factory
from src.infrastructure.repositories.sqlalchemy_memory_repository import (
    SQLAlchemyMemoryRepository,
)
from src.infrastructure.vector.qdrant_store import QdrantVectorStore


def _create_rag_pipeline(vector_store, llm_provider, settings):
    from src.ai.rag.pipeline import RAGPipeline

    return RAGPipeline(
        vector_store=vector_store,
        llm_provider=llm_provider,
        app_settings=settings,
    )


def _create_health_coach_graph(llm_provider, settings, rag_pipeline):
    from src.ai.graphs.health_coach import HealthCoachGraph

    return HealthCoachGraph(
        llm_provider=llm_provider,
        app_settings=settings,
        rag_pipeline=rag_pipeline,
    )


def _create_nutrition_coach_agent(llm_provider, settings):
    from src.ai.agents.nutrition_coach import NutritionCoachAgent

    return NutritionCoachAgent(llm_provider=llm_provider, app_settings=settings)


class Container(containers.DeclarativeContainer):
    wiring_config = containers.WiringConfiguration(
        packages=[
            "src.presentation.api.v1.routers",
            "src.presentation.dependencies",
        ],
    )

    config = providers.Singleton(get_settings)

    redis_client = providers.Singleton(RedisClient, settings=config)
    vector_store = providers.Singleton(QdrantVectorStore, settings=config)
    llm_provider = providers.Singleton(OpenAILLMProvider, settings=config)
    jwt_service = providers.Singleton(JWTService, settings=config)
    google_oauth = providers.Singleton(GoogleOAuthService, settings=config)

    session_factory = providers.Object(async_session_factory)

    rag_pipeline = providers.Singleton(
        _create_rag_pipeline,
        vector_store=vector_store,
        llm_provider=llm_provider,
        settings=config,
    )
    health_coach_graph = providers.Singleton(
        _create_health_coach_graph,
        llm_provider=llm_provider,
        settings=config,
        rag_pipeline=rag_pipeline,
    )
    nutrition_coach_agent = providers.Singleton(
        _create_nutrition_coach_agent,
        llm_provider=llm_provider,
        settings=config,
    )


def create_repositories(session) -> dict:
    """Factory for session-scoped repositories."""
    return {
        "user_repo": SQLAlchemyUserRepository(session),
        "meal_repo": SQLAlchemyMealRepository(session),
        "goal_repo": SQLAlchemyGoalRepository(session),
        "tracking_repo": SQLAlchemyTrackingRepository(session),
        "conversation_repo": SQLAlchemyConversationRepository(session),
        "subscription_repo": SQLAlchemySubscriptionRepository(session),
        "notification_repo": NotificationRepository(session),
        "health_report_repo": HealthReportRepository(session),
        "memory_repo": SQLAlchemyMemoryRepository(session),
    }
