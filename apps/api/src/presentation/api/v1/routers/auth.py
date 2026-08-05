from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import RedirectResponse

from src.application.dto.auth_dto import LoginDTO, RegisterDTO
from src.core.exceptions import AlreadyExistsError, AuthenticationError, DomainException
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _get_factory(
    session: Annotated[AsyncSession, Depends(get_session)],
    container: Annotated[object, Depends(get_container)],
) -> UseCaseFactory:
    return UseCaseFactory(session, container)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> TokenResponse:
    try:
        result = await factory.auth().register(RegisterDTO(**body.model_dump()))
        return TokenResponse(**result.model_dump())
    except AlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.message) from exc


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> TokenResponse:
    try:
        result = await factory.auth().login(LoginDTO(**body.model_dump()))
        return TokenResponse(**result.model_dump())
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from exc


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    body: RefreshTokenRequest,
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> TokenResponse:
    try:
        result = await factory.auth().refresh(body.refresh_token)
        return TokenResponse(**result.model_dump())
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from exc


@router.get("/google/start")
async def google_oauth_start(
    request: Request,
    container: Annotated[object, Depends(get_container)],
) -> RedirectResponse:
    oauth = container.google_oauth()
    url = await oauth.get_authorization_url(request)
    return RedirectResponse(url=url)


@router.get("/google/callback", response_model=TokenResponse)
async def google_oauth_callback(
    request: Request,
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
    container: Annotated[object, Depends(get_container)],
) -> TokenResponse:
    try:
        oauth = container.google_oauth()
        user_info = await oauth.authorize_access_token(request)
        result = await factory.auth().google_oauth_callback(
            provider_user_id=user_info["provider_user_id"],
            email=user_info["email"],
            full_name=user_info.get("full_name"),
            avatar_url=user_info.get("avatar_url"),
            access_token=user_info.get("access_token"),
        )
        return TokenResponse(**result.model_dump())
    except DomainException as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.message) from exc
