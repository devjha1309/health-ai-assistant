from fastapi import APIRouter

from src.presentation.api.v1.routers.auth import router as auth_router
from src.presentation.api.v1.routers.chat import router as chat_router
from src.presentation.api.v1.routers.dashboard import router as dashboard_router
from src.presentation.api.v1.routers.diet import router as diet_router
from src.presentation.api.v1.routers.goals import router as goals_router
from src.presentation.api.v1.routers.ingest import router as ingest_router
from src.presentation.api.v1.routers.meals import router as meals_router
from src.presentation.api.v1.routers.notifications import router as notifications_router
from src.presentation.api.v1.routers.rag import router as rag_router
from src.presentation.api.v1.routers.reports import router as reports_router
from src.presentation.api.v1.routers.subscriptions import router as subscriptions_router
from src.presentation.api.v1.routers.tracking import router as tracking_router
from src.presentation.api.v1.routers.users import router as users_router
from src.presentation.api.v1.routers.workouts import router as workouts_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(meals_router)
api_router.include_router(tracking_router)
api_router.include_router(workouts_router)
api_router.include_router(goals_router)
api_router.include_router(chat_router)
api_router.include_router(diet_router)
api_router.include_router(reports_router)
api_router.include_router(subscriptions_router)
api_router.include_router(notifications_router)
api_router.include_router(rag_router)
api_router.include_router(ingest_router)
api_router.include_router(dashboard_router)
