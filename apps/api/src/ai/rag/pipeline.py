from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any
from uuid import NAMESPACE_URL, uuid5

import structlog
from langchain_core.documents import Document

from src.ai.rag.attribution import CitationFormatter
from src.ai.rag.chunking import ChunkingService
from src.ai.rag.compression import ContextCompressor
from src.ai.rag.embeddings import EmbeddingService
from src.ai.rag.hybrid_search import HybridSearchService
from src.ai.rag.loaders import DirectoryLoader
from src.ai.rag.reranker import RerankerService
from src.ai.rag.types import RetrievedChunk
from src.config.settings import Settings, settings

if TYPE_CHECKING:
    from src.domain.interfaces.llm_provider import LLMProvider
    from src.infrastructure.vector.qdrant_store import QdrantVectorStore

logger = structlog.get_logger(__name__)


class RAGPipeline:
    """End-to-end RAG ingestion and retrieval pipeline."""

    def __init__(
        self,
        *,
        vector_store: QdrantVectorStore | None = None,
        llm_provider: LLMProvider | None = None,
        app_settings: Settings | None = None,
        embedding_service: EmbeddingService | None = None,
        chunking_service: ChunkingService | None = None,
        hybrid_search: HybridSearchService | None = None,
        reranker: RerankerService | None = None,
        compressor: ContextCompressor | None = None,
    ) -> None:
        if vector_store is None:
            raise ValueError("vector_store is required")

        self._settings = app_settings or settings
        self._vector_store = vector_store
        self._llm_provider = llm_provider
        self._embeddings = embedding_service or EmbeddingService(llm_provider=llm_provider)
        self._chunking = chunking_service or ChunkingService()
        self._hybrid_search = hybrid_search or HybridSearchService(
            vector_store=self._vector_store,
            embedding_service=self._embeddings,
            app_settings=self._settings,
        )
        self._reranker = reranker or RerankerService(llm_provider=llm_provider)
        self._compressor = compressor or ContextCompressor(llm_provider=llm_provider)

    async def ingest_path(self, path: str | Path) -> int:
        documents = DirectoryLoader().load(Path(path))
        return await self.ingest_documents(documents)

    async def ingest_documents(self, documents: list[Document]) -> int:
        if not documents:
            return 0

        chunks = self._chunking.split_documents(documents)
        texts = [chunk.page_content for chunk in chunks]
        vectors = await self._embeddings.aembed_documents(texts)
        dimension = len(vectors[0])
        await self._vector_store.ensure_collection(dimension)

        ids: list[str] = []
        metadatas: list[dict[str, Any]] = []
        for chunk in chunks:
            source = str(chunk.metadata.get("source", "unknown"))
            chunk_index = chunk.metadata.get("chunk_index", 0)
            point_id = str(uuid5(NAMESPACE_URL, f"{source}:{chunk_index}"))
            ids.append(point_id)
            metadatas.append(dict(chunk.metadata))

        count = await self._vector_store.upsert_documents(
            ids=ids,
            vectors=vectors,
            texts=texts,
            metadatas=metadatas,
        )
        logger.info("rag_ingest_complete", chunks=count)
        return count

    async def ingest(self, content: str, metadata: dict[str, Any]) -> dict[str, Any]:
        document = Document(page_content=content, metadata=metadata)
        count = await self.ingest_documents([document])
        return {"chunks_ingested": count, "status": "ingested"}

    async def retrieve(
        self,
        query: str,
        *,
        top_k: int | None = None,
        rerank_top_n: int | None = None,
        compress: bool = True,
        filter_conditions: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        hits = await self._hybrid_search.search(query, top_k=top_k, filter_conditions=filter_conditions)
        ranked = await self._reranker.rerank(query, hits, top_n=rerank_top_n)

        if compress:
            compressed = await self._compressor.compress(query, ranked)
            return [
                RetrievedChunk(
                    document_id=item.document_id,
                    source=item.source or "unknown",
                    page=item.page,
                    score=next((r.score for r in ranked if r.document_id == item.document_id), 0.0),
                    text=item.text,
                    chunk_index=item.chunk_index,
                    metadata={"compressed": True},
                )
                for item in compressed
            ]

        return [
            RetrievedChunk(
                document_id=item.document_id,
                source=item.source or "unknown",
                page=item.page,
                score=item.score,
                text=item.text,
                chunk_index=item.chunk_index,
                metadata=item.metadata or {},
            )
            for item in ranked
        ]

    async def search(
        self,
        query: str,
        *,
        limit: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        chunks = await self.retrieve(query, top_k=limit, filter_conditions=filters)
        return [
            {
                "id": chunk.document_id,
                "score": chunk.score,
                "content": chunk.text,
                "metadata": {
                    "source": chunk.source,
                    "page": chunk.page,
                    "chunk_index": chunk.chunk_index,
                    **chunk.metadata,
                },
            }
            for chunk in chunks
        ]

    async def retrieve_context(self, query: str, **kwargs: Any) -> str:
        chunks = await self.retrieve(query, **kwargs)
        lines = []
        for index, chunk in enumerate(chunks, start=1):
            source = chunk.source
            page = f", page {chunk.page}" if chunk.page else ""
            lines.append(f"[{index}] ({source}{page})\n{chunk.text}")
        return "\n\n".join(lines)

    async def answer(self, query: str, **kwargs: Any) -> str:
        chunks = await self.retrieve(query, **kwargs)
        context = CitationFormatter(chunks).context_block()
        if self._llm_provider is None:
            return context

        answer = await self._llm_provider.generate(
            prompt=f"Query: {query}\n\nUse the context and include inline citations like [1], [2].",
            system=(
                "You are a health assistant. Answer using only the provided context. "
                "Cite sources inline for every factual claim.\n\n"
                f"Context:\n{context}"
            ),
            temperature=0.2,
        )
        return CitationFormatter(chunks).ensure_citations(answer)
