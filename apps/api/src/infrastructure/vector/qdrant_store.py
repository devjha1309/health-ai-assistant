from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

import structlog
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchText,
    MatchValue,
    PointStruct,
    TextIndexParams,
    TokenizerType,
    VectorParams,
)

from src.config.settings import Settings
from src.domain.interfaces.vector_store import VectorStore

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class VectorSearchResult:
    id: str
    score: float
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


class QdrantVectorStore(VectorStore):
    """Async Qdrant vector store with dense and keyword hybrid retrieval."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
        )
        self._collection = settings.qdrant_collection
        self._vector_size = 3072  # text-embedding-3-large

    @property
    def collection_name(self) -> str:
        return self._collection

    async def connect(self) -> None:
        await self.ensure_collection()

    async def disconnect(self) -> None:
        await self._client.close()

    async def ensure_collection(self, vector_size: int | None = None) -> None:
        size = vector_size or self._vector_size
        collections = await self._client.get_collections()
        exists = any(collection.name == self._collection for collection in collections.collections)
        if not exists:
            await self._client.create_collection(
                collection_name=self._collection,
                vectors_config=VectorParams(size=size, distance=Distance.COSINE),
            )
            await self._client.create_payload_index(
                collection_name=self._collection,
                field_name="text",
                field_schema=TextIndexParams(
                    type="text",
                    tokenizer=TokenizerType.WORD,
                    min_token_len=2,
                    max_token_len=30,
                    lowercase=True,
                ),
            )
            logger.info("qdrant_collection_created", collection=self._collection, vector_size=size)
            return

        info = await self._client.get_collection(self._collection)
        existing_size = info.config.params.vectors.size  # type: ignore[union-attr]
        if existing_size != size:
            raise ValueError(
                f"Collection {self._collection} vector size {existing_size} "
                f"does not match expected {size}"
            )

    async def upsert(
        self,
        id: str,
        vector: list[float],
        payload: dict[str, Any],
        sparse_vector: dict[int, float] | None = None,
    ) -> None:
        point = PointStruct(id=self._normalize_id(id), vector=vector, payload=payload)
        await self._client.upsert(collection_name=self._collection, points=[point], wait=True)

    async def upsert_documents(
        self,
        *,
        ids: list[str],
        vectors: list[list[float]],
        texts: list[str],
        metadatas: list[dict[str, Any]],
    ) -> int:
        if not (len(ids) == len(vectors) == len(texts) == len(metadatas)):
            raise ValueError("ids, vectors, texts, and metadatas must have the same length")

        points: list[PointStruct] = []
        for point_id, vector, text, metadata in zip(ids, vectors, texts, metadatas, strict=True):
            payload = {**metadata, "text": text}
            points.append(
                PointStruct(
                    id=self._normalize_id(point_id),
                    vector=vector,
                    payload=payload,
                )
            )
        await self._client.upsert(collection_name=self._collection, points=points, wait=True)
        return len(points)

    async def search(
        self,
        query_vector: list[float],
        limit: int = 10,
        filter_conditions: dict[str, Any] | None = None,
        sparse_vector: dict[int, float] | None = None,
        score_threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        qdrant_filter = None
        if filter_conditions:
            conditions = [
                FieldCondition(key=key, match=MatchValue(value=value))
                for key, value in filter_conditions.items()
            ]
            qdrant_filter = Filter(must=conditions)

        results = await self._client.search(
            collection_name=self._collection,
            query_vector=query_vector,
            limit=limit,
            query_filter=qdrant_filter,
            score_threshold=score_threshold,
            with_payload=True,
        )
        return [
            {
                "id": str(result.id),
                "score": float(result.score or 0.0),
                "payload": result.payload or {},
            }
            for result in results
        ]

    async def search_results(
        self,
        *,
        query_vector: list[float],
        top_k: int = 10,
        filter_conditions: dict[str, Any] | None = None,
        score_threshold: float | None = None,
    ) -> list[VectorSearchResult]:
        raw = await self.search(
            query_vector=query_vector,
            limit=top_k,
            filter_conditions=filter_conditions,
            score_threshold=score_threshold,
        )
        return [self._to_result(item) for item in raw]

    async def hybrid_search(
        self,
        *,
        query_vector: list[float],
        query_text: str,
        top_k: int = 10,
        filter_conditions: dict[str, Any] | None = None,
        score_threshold: float | None = None,
    ) -> list[VectorSearchResult]:
        dense_hits = await self.search_results(
            query_vector=query_vector,
            top_k=top_k,
            filter_conditions=filter_conditions,
            score_threshold=score_threshold,
        )
        keyword_hits = await self.keyword_search(
            query_text=query_text,
            top_k=top_k,
            filter_conditions=filter_conditions,
        )
        return self.reciprocal_rank_fusion(
            [dense_hits, keyword_hits],
            top_k=top_k,
            k=self._settings.rag_rrf_k,
        )

    async def keyword_search(
        self,
        *,
        query_text: str,
        top_k: int,
        filter_conditions: dict[str, Any] | None = None,
    ) -> list[VectorSearchResult]:
        tokens = [token.strip(".,;:!?\"'()[]{}") for token in query_text.lower().split()]
        tokens = [token for token in tokens if len(token) >= 2]
        if not tokens:
            return []

        should_conditions = [FieldCondition(key="text", match=MatchText(text=token)) for token in tokens[:8]]
        must_conditions = []
        if filter_conditions:
            must_conditions = [
                FieldCondition(key=key, match=MatchValue(value=value))
                for key, value in filter_conditions.items()
            ]
        scroll_filter = Filter(must=must_conditions or None, should=should_conditions)

        records, _ = await self._client.scroll(
            collection_name=self._collection,
            scroll_filter=scroll_filter,
            limit=top_k,
            with_payload=True,
            with_vectors=False,
        )

        results: list[VectorSearchResult] = []
        for rank, record in enumerate(records):
            payload = record.payload or {}
            text = str(payload.get("text", ""))
            metadata = {key: value for key, value in payload.items() if key != "text"}
            results.append(
                VectorSearchResult(
                    id=str(record.id),
                    score=1.0 / (rank + 1),
                    text=text,
                    metadata=metadata,
                )
            )
        return results

    async def delete(self, ids: list[str]) -> None:
        await self._client.delete(
            collection_name=self._collection,
            points_selector=[self._normalize_id(point_id) for point_id in ids],
        )

    @staticmethod
    def reciprocal_rank_fusion(
        ranked_lists: list[list[VectorSearchResult]],
        *,
        top_k: int,
        k: int,
    ) -> list[VectorSearchResult]:
        fused_scores: dict[str, float] = {}
        fused_items: dict[str, VectorSearchResult] = {}

        for result_list in ranked_lists:
            for rank, item in enumerate(result_list):
                fused_scores[item.id] = fused_scores.get(item.id, 0.0) + 1.0 / (k + rank + 1)
                fused_items.setdefault(item.id, item)

        ordered_ids = sorted(fused_scores, key=lambda item_id: fused_scores[item_id], reverse=True)[:top_k]
        return [
            VectorSearchResult(
                id=item_id,
                score=fused_scores[item_id],
                text=fused_items[item_id].text,
                metadata=fused_items[item_id].metadata,
            )
            for item_id in ordered_ids
        ]

    @staticmethod
    def _to_result(hit: dict[str, Any]) -> VectorSearchResult:
        payload = hit.get("payload", {})
        text = str(payload.get("text", ""))
        metadata = {key: value for key, value in payload.items() if key != "text"}
        return VectorSearchResult(
            id=str(hit["id"]),
            score=float(hit.get("score", 0.0)),
            text=text,
            metadata=metadata,
        )

    @staticmethod
    def _normalize_id(value: str) -> str:
        try:
            uuid.UUID(value)
            return value
        except ValueError:
            return str(uuid.uuid5(uuid.NAMESPACE_URL, value))
