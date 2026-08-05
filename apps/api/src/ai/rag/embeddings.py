from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_openai import OpenAIEmbeddings

from src.config.settings import settings

if TYPE_CHECKING:
    from src.domain.interfaces.llm_provider import LLMProvider


class EmbeddingService:
    """OpenAI embedding service with batch support."""

    def __init__(
        self,
        *,
        model: str | None = None,
        api_key: str | None = None,
        batch_size: int = 64,
        llm_provider: LLMProvider | None = None,
    ) -> None:
        self._batch_size = batch_size
        self._llm_provider = llm_provider
        self._model = model or settings.embedding_model
        self._embeddings = OpenAIEmbeddings(
            model=self._model,
            api_key=api_key or settings.openai_api_key,
        )

    @property
    def model(self) -> str:
        return self._model

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self._llm_provider is not None:
            vectors: list[list[float]] = []
            for start in range(0, len(texts), self._batch_size):
                batch = texts[start : start + self._batch_size]
                vectors.extend(await self._llm_provider.embed(batch))
            return vectors

        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = texts[start : start + self._batch_size]
            vectors.extend(self._embeddings.embed_documents(batch))
        return vectors

    async def aembed_query(self, text: str) -> list[float]:
        if self._llm_provider is not None:
            vectors = await self._llm_provider.embed([text])
            return vectors[0]
        return self._embeddings.embed_query(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = texts[start : start + self._batch_size]
            vectors.extend(self._embeddings.embed_documents(batch))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embeddings.embed_query(text)

    async def aembedding_dimension(self) -> int:
        probe = await self.aembed_query("dimension probe")
        return len(probe)
