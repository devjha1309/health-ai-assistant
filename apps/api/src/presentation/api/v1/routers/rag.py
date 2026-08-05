from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities.user import User
from src.infrastructure.database.session import get_session
from src.presentation.dependencies.auth import get_current_user
from src.presentation.dependencies.container import get_container
from src.presentation.dependencies.use_cases import UseCaseFactory
from src.presentation.schemas.rag import (
    IngestDocumentRequest,
    IngestResponse,
    SearchRequest,
    SearchResultResponse,
)

router = APIRouter(prefix="/rag", tags=["rag"])


def _get_factory(
    session: Annotated[AsyncSession, Depends(get_session)],
    container: Annotated[object, Depends(get_container)],
) -> UseCaseFactory:
    return UseCaseFactory(session, container)


@router.post("/ingest", response_model=IngestResponse, status_code=status.HTTP_201_CREATED)
async def ingest_document(
    body: IngestDocumentRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> IngestResponse:
    metadata = body.metadata or {}
    metadata["user_id"] = str(current_user.id)
    result = await factory.rag().ingest_document(body.content, metadata)
    return IngestResponse(**result)


@router.post("/search", response_model=list[SearchResultResponse])
async def search_documents(
    body: SearchRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    factory: Annotated[UseCaseFactory, Depends(_get_factory)],
) -> list[SearchResultResponse]:
    filters = body.filters or {}
    filters.setdefault("user_id", str(current_user.id))
    results = await factory.rag().search(body.query, body.limit, filters)
    return [SearchResultResponse(**r) for r in results]
