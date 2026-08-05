#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

import structlog

from src.ai.rag.pipeline import RAGPipeline
from src.config.settings import settings
from src.infrastructure.ai.openai_provider import OpenAILLMProvider
from src.infrastructure.vector.qdrant_store import QdrantVectorStore

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.dev.ConsoleRenderer(),
    ]
)
logger = structlog.get_logger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ingest health knowledge documents into Qdrant.")
    parser.add_argument(
        "--path",
        type=Path,
        default=Path(__file__).resolve().parents[5] / "knowledge",
        help="Path to a file or directory to ingest.",
    )
    parser.add_argument(
        "--query",
        type=str,
        default=None,
        help="Optional retrieval smoke-test query after ingestion.",
    )
    return parser


async def _run(path: Path, query: str | None) -> int:
    vector_store = QdrantVectorStore(settings)
    llm_provider = OpenAILLMProvider(settings)
    pipeline = RAGPipeline(vector_store=vector_store, llm_provider=llm_provider, app_settings=settings)

    count = await pipeline.ingest_path(path)
    logger.info("ingest_complete", path=str(path), chunks=count)

    if query:
        chunks = await pipeline.retrieve(query)
        logger.info("retrieval_smoke_test", query=query, results=len(chunks))
        for chunk in chunks[:3]:
            logger.info(
                "retrieved_chunk",
                source=chunk.source,
                page=chunk.page,
                score=round(chunk.score, 4),
                preview=chunk.text[:160],
            )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path: Path = args.path.resolve()

    if not path.exists():
        logger.error("ingest_path_missing", path=str(path))
        return 1

    return asyncio.run(_run(path, args.query))


if __name__ == "__main__":
    raise SystemExit(main())
