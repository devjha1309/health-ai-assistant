from __future__ import annotations

from dataclasses import dataclass

import structlog

from src.ai.rag.embeddings import EmbeddingService
from src.config.settings import Settings, settings
from src.infrastructure.vector.qdrant_store import QdrantVectorStore, VectorSearchResult

logger = structlog.get_logger(__name__)


def reciprocal_rank_fusion(
    rankings: list[list[str]],
    *,
    k: int = 60,
) -> list[tuple[str, float]]:
    """Fuse multiple ranked document ID lists using Reciprocal Rank Fusion."""
    if k <= 0:
        raise ValueError("k must be positive")

    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)

    return sorted(scores.items(), key=lambda item: item[1], reverse=True)


@dataclass(slots=True)
class HybridSearchHit:
    document_id: str
    text: str
    score: float
    source: str | None = None
    page: int | None = None
    chunk_index: int | None = None
    metadata: dict | None = None


class HybridSearchService:
    """Dense + keyword retrieval with reciprocal rank fusion."""

    def __init__(
        self,
        *,
        vector_store: QdrantVectorStore,
        embedding_service: EmbeddingService,
        top_k: int | None = None,
        rrf_k: int | None = None,
        app_settings: Settings | None = None,
    ) -> None:
        self._vector_store = vector_store
        self._embeddings = embedding_service
        self._settings = app_settings or settings
        self._top_k = top_k or self._settings.rag_top_k
        self._rrf_k = rrf_k or self._settings.rag_rrf_k

    async def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        filter_conditions: dict | None = None,
    ) -> list[HybridSearchHit]:
        limit = top_k or self._top_k
        query_vector = await self._embeddings.aembed_query(query)
        hits = await self._vector_store.hybrid_search(
            query_vector=query_vector,
            query_text=query,
            top_k=limit,
            filter_conditions=filter_conditions,
        )
        return [self._to_hit(item) for item in hits]

    @staticmethod
    def _to_hit(result: VectorSearchResult) -> HybridSearchHit:
        metadata = result.metadata or {}
        page = metadata.get("page")
        chunk_index = metadata.get("chunk_index")
        return HybridSearchHit(
            document_id=result.id,
            text=result.text,
            score=result.score,
            source=str(metadata.get("source")) if metadata.get("source") else None,
            page=int(page) if page is not None else None,
            chunk_index=int(chunk_index) if chunk_index is not None else None,
            metadata=metadata,
        )
