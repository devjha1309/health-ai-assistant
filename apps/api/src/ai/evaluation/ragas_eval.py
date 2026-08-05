from __future__ import annotations

from dataclasses import dataclass, field

import structlog

from src.ai.rag.evaluation import RAGEvaluator
from src.ai.rag.pipeline import RAGPipeline, RetrievedChunk

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class RAGASCase:
    query: str
    expected_topics: list[str] = field(default_factory=list)
    reference_answer: str | None = None


@dataclass(slots=True)
class RAGASCaseResult:
    query: str
    answer: str
    faithfulness: float
    relevance: float
    citation_coverage: float
    topic_recall: float
    chunks: list[RetrievedChunk] = field(default_factory=list)


class RAGASBatchEvaluator:
    """Batch evaluation harness for RAG answer quality."""

    def __init__(
        self,
        *,
        rag_pipeline: RAGPipeline,
        evaluator: RAGEvaluator | None = None,
    ) -> None:
        self._rag = rag_pipeline
        self._evaluator = evaluator or RAGEvaluator()

    async def evaluate_cases(self, cases: list[RAGASCase]) -> list[RAGASCaseResult]:
        results: list[RAGASCaseResult] = []
        for case in cases:
            results.append(await self.evaluate_case(case))
        return results

    async def evaluate_case(self, case: RAGASCase) -> RAGASCaseResult:
        chunks = await self._rag.retrieve(case.query)
        answer = await self._rag.answer(case.query)
        metrics = await self._evaluator.evaluate(query=case.query, answer=answer, chunks=chunks)
        topic_recall = self._topic_recall(answer, case.expected_topics)
        return RAGASCaseResult(
            query=case.query,
            answer=answer,
            faithfulness=metrics.faithfulness,
            relevance=metrics.relevance,
            citation_coverage=metrics.citation_coverage,
            topic_recall=topic_recall,
            chunks=chunks,
        )

    def summarize(self, results: list[RAGASCaseResult]) -> dict[str, float]:
        if not results:
            return {
                "faithfulness": 0.0,
                "relevance": 0.0,
                "citation_coverage": 0.0,
                "topic_recall": 0.0,
            }
        count = len(results)
        return {
            "faithfulness": sum(item.faithfulness for item in results) / count,
            "relevance": sum(item.relevance for item in results) / count,
            "citation_coverage": sum(item.citation_coverage for item in results) / count,
            "topic_recall": sum(item.topic_recall for item in results) / count,
        }

    @staticmethod
    def _topic_recall(answer: str, expected_topics: list[str]) -> float:
        if not expected_topics:
            return 1.0
        answer_lower = answer.lower()
        hits = sum(1 for topic in expected_topics if topic.lower() in answer_lower)
        return hits / len(expected_topics)
