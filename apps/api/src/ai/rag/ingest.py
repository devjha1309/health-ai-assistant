"""Knowledge base ingestion helpers."""

from __future__ import annotations

from pathlib import Path

from src.ai.rag.chunking import ChunkingService
from src.ai.rag.loaders import DirectoryLoader
from src.ai.rag.pipeline import RAGPipeline
from src.config.settings import settings
from src.infrastructure.ai.openai_provider import OpenAILLMProvider
from src.infrastructure.vector.qdrant_store import QdrantVectorStore


async def ingest_directory(knowledge_dir: Path) -> dict[str, int]:
    """Ingest a knowledge directory into the vector store."""
    if not knowledge_dir.exists():
        raise FileNotFoundError(f"Knowledge directory not found: {knowledge_dir}")

    vector_store = QdrantVectorStore(settings)
    llm_provider = OpenAILLMProvider(settings)
    pipeline = RAGPipeline(vector_store=vector_store, llm_provider=llm_provider, app_settings=settings)

    documents = DirectoryLoader().load(knowledge_dir)
    chunks_created = await pipeline.ingest_documents(documents)
    files_processed = len({doc.metadata.get("source") for doc in documents})

    return {
        "files_processed": files_processed,
        "chunks_created": chunks_created,
    }


def chunk_text(content: str) -> list[str]:
    """Split raw text into chunks using the configured chunking service."""
    from langchain_core.documents import Document

    service = ChunkingService()
    chunks = service.split_documents([Document(page_content=content, metadata={})])
    return [chunk.page_content for chunk in chunks]
