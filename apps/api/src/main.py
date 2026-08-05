from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app
from starlette.middleware.sessions import SessionMiddleware

from src.config.container import Container
from src.config.logging import setup_logging
from src.config.settings import get_settings
from src.core.exceptions import DomainException
from src.presentation.api.v1.routers import api_router
from src.presentation.dependencies.container import set_container

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    container = Container()
    set_container(container)

    redis = container.redis_client()
    await redis.connect()

    vector_store = container.vector_store()
    await vector_store.connect()

    container.wire()

    yield

    await vector_store.disconnect()
    await redis.disconnect()
    container.unwire()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret_key,
        same_site="lax",
        https_only=False,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(DomainException)
    async def domain_exception_handler(request: Request, exc: DomainException) -> JSONResponse:
        status_code = status.HTTP_400_BAD_REQUEST
        if exc.code == "not_found":
            status_code = status.HTTP_404_NOT_FOUND
        elif exc.code == "authentication_error":
            status_code = status.HTTP_401_UNAUTHORIZED
        elif exc.code == "authorization_error":
            status_code = status.HTTP_403_FORBIDDEN
        elif exc.code == "already_exists":
            status_code = status.HTTP_409_CONFLICT
        return JSONResponse(status_code=status_code, content={"detail": exc.message, "code": exc.code})

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/health")
    async def health_check() -> dict:
        return {
            "status": "healthy",
            "service": "VitaCoach API",
            "brand": "VitaCoach",
            "app": settings.app_name,
            "env": settings.app_env,
        }

    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    return app


app = create_app()
