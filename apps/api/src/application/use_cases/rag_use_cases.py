from typing import Any

from src.domain.interfaces.llm_provider import LLMProvider
from src.domain.interfaces.vector_store import VectorStore


class RAGUseCases:
    def __init__(
        self,
        rag_pipeline: object | None = None,
        vector_store: VectorStore | None = None,
        llm_provider: LLMProvider | None = None,
    ) -> None:
        self._rag_pipeline = rag_pipeline
        self._vector_store = vector_store
        self._llm_provider = llm_provider

    async def ingest_document(self, content: str, metadata: dict[str, Any] | None = None) -> dict:
        if self._rag_pipeline:
            return await self._rag_pipeline.ingest(content, metadata or {})
        if self._vector_store and self._llm_provider:
            embeddings = await self._llm_provider.embed([content])
            doc_id = metadata.get("id", str(hash(content)))
            await self._vector_store.upsert(doc_id, embeddings[0], metadata or {"content": content})
            return {"id": doc_id, "status": "ingested"}
        return {"status": "skipped", "reason": "RAG pipeline not configured"}

    async def search(self, query: str, limit: int = 10, filters: dict | None = None) -> list[dict]:
        if self._rag_pipeline:
            return await self._rag_pipeline.search(query, limit=limit, filters=filters)
        if self._vector_store and self._llm_provider:
            embeddings = await self._llm_provider.embed([query])
            return await self._vector_store.search(embeddings[0], limit=limit, filter_conditions=filters)
        return []
