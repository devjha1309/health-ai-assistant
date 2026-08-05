from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import structlog

from src.ai.rag.attribution import CitationFormatter
from src.ai.rag.types import RetrievedChunk

if TYPE_CHECKING:
    from src.domain.interfaces.llm_provider import LLMProvider

from src.config.settings import Settings, settings

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class RAGEvaluationResult:
    faithfulness: float
    relevance: float
    citation_coverage: float
    details: dict[str, object] = field(default_factory=dict)


class RAGEvaluator:
    """Evaluate RAG answers for faithfulness, relevance, and citation coverage."""

    def __init__(
        self,
        *,
        llm_provider: LLMProvider | None = None,
        app_settings: Settings | None = None,
    ) -> None:
        self._llm_provider = llm_provider
        self._settings = app_settings or settings

    async def evaluate(
        self,
        *,
        query: str,
        answer: str,
        chunks: list[RetrievedChunk],
    ) -> RAGEvaluationResult:
        faithfulness = await self._llm_score(
            query=query,
            answer=answer,
            chunks=chunks,
            metric="faithfulness",
            rubric=(
                "Score 0.0-1.0 how well the answer is supported by the provided context "
                "without unsupported claims."
            ),
        )
        relevance = await self._llm_score(
            query=query,
            answer=answer,
            chunks=chunks,
            metric="relevance",
            rubric="Score 0.0-1.0 how directly the answer addresses the user query.",
        )
        citation_coverage = self._citation_coverage(answer, chunks)
        return RAGEvaluationResult(
            faithfulness=faithfulness,
            relevance=relevance,
            citation_coverage=citation_coverage,
            details={
                "chunk_count": len(chunks),
                "answer_length": len(answer),
            },
        )

    async def _llm_score(
        self,
        *,
        query: str,
        answer: str,
        chunks: list[RetrievedChunk],
        metric: str,
        rubric: str,
    ) -> float:
        context = CitationFormatter(chunks).context_block()
        if self._llm_provider is None:
            return 0.0

        content = await self._llm_provider.generate(
            prompt=f"Query:\n{query}\n\nContext:\n{context}\n\nAnswer:\n{answer}",
            system=f"You are an evaluator. {rubric} Return JSON: {{\"{metric}\": <float>}}",
            temperature=0,
        )
        match = re.search(r"\{.*\}", content, flags=re.DOTALL)
        if not match:
            return 0.0
        try:
            payload = json.loads(match.group(0))
            return float(payload.get(metric, 0.0))
        except (json.JSONDecodeError, TypeError, ValueError):
            logger.warning("rag_eval_parse_failed", metric=metric)
            return 0.0

    @staticmethod
    def _citation_coverage(answer: str, chunks: list[RetrievedChunk]) -> float:
        if not chunks:
            return 1.0 if not answer.strip() else 0.0

        cited = {int(value) for value in re.findall(r"\[(\d+)\]", answer)}
        if not cited:
            return 0.0

        valid_indices = set(range(1, len(chunks) + 1))
        covered = len(cited & valid_indices)
        return min(1.0, covered / max(1, len(valid_indices)))
