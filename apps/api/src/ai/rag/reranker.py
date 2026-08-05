from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from src.infrastructure.ai.llm_factory import build_chat_model

from src.ai.rag.hybrid_search import HybridSearchHit
from src.config.settings import Settings, settings

if TYPE_CHECKING:
    from src.domain.interfaces.llm_provider import LLMProvider

logger = structlog.get_logger(__name__)


@dataclass(slots=True)
class RankedHit:
    document_id: str
    text: str
    score: float
    source: str | None = None
    page: int | None = None
    chunk_index: int | None = None
    metadata: dict | None = None


class RerankerService:
    """LLM-based cross-encoder style reranker for retrieved passages."""

    def __init__(
        self,
        *,
        model: str | None = None,
        api_key: str | None = None,
        top_n: int | None = None,
        llm_provider: LLMProvider | None = None,
        app_settings: Settings | None = None,
    ) -> None:
        self._settings = app_settings or settings
        self._top_n = top_n or self._settings.rag_rerank_top_n
        self._llm_provider = llm_provider
        self._llm = build_chat_model(self._settings, temperature=0, model=model)
        if api_key:
            self._llm.openai_api_key = api_key

    async def rerank(
        self,
        query: str,
        hits: list[HybridSearchHit],
        *,
        top_n: int | None = None,
    ) -> list[RankedHit]:
        if not hits:
            return []

        limit = top_n or self._top_n
        candidates = hits[: max(limit * 3, limit)]
        scored = await self._score_candidates(query, candidates)
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:limit]

    async def _score_candidates(self, query: str, hits: list[HybridSearchHit]) -> list[RankedHit]:
        if self._llm_provider is not None:
            prompt = self._build_prompt(query, hits)
            content = await self._llm_provider.generate(
                prompt=prompt,
                system=(
                    "You are a relevance scoring model. Rate each passage 0.0-10.0 for how well "
                    'it answers the query. Return strict JSON: {"scores":[{"id":"<id>","score":<float>}, ...]}'
                ),
                temperature=0,
            )
        else:
            response = await self._llm.ainvoke(
                [
                    SystemMessage(
                        content=(
                            "You are a relevance scoring model. Rate each passage 0.0-10.0 for "
                            "how well it answers the query. Return strict JSON: "
                            '{"scores":[{"id":"<id>","score":<float>}, ...]}'
                        )
                    ),
                    HumanMessage(content=self._build_prompt(query, hits)),
                ]
            )
            content = str(response.content)

        score_map = self._parse_scores(content)
        ranked: list[RankedHit] = []
        for hit in hits:
            score = score_map.get(hit.document_id, self._heuristic_score(query, hit.text))
            ranked.append(
                RankedHit(
                    document_id=hit.document_id,
                    text=hit.text,
                    score=score,
                    source=hit.source,
                    page=hit.page,
                    chunk_index=hit.chunk_index,
                    metadata=hit.metadata,
                )
            )
        return ranked

    @staticmethod
    def _build_prompt(query: str, hits: list[HybridSearchHit]) -> str:
        passages = []
        for hit in hits:
            passages.append(
                f"ID: {hit.document_id}\nSource: {hit.source or 'unknown'}\nText: {hit.text[:1200]}"
            )
        joined = "\n\n---\n\n".join(passages)
        return f"Query:\n{query}\n\nPassages:\n{joined}"

    @staticmethod
    def _parse_scores(content: str) -> dict[str, float]:
        match = re.search(r"\{.*\}", content, flags=re.DOTALL)
        if not match:
            return {}
        try:
            payload = json.loads(match.group(0))
        except json.JSONDecodeError:
            logger.warning("reranker_json_parse_failed")
            return {}

        scores: dict[str, float] = {}
        for item in payload.get("scores", []):
            doc_id = str(item.get("id", ""))
            if not doc_id:
                continue
            scores[doc_id] = float(item.get("score", 0.0))
        return scores

    @staticmethod
    def _heuristic_score(query: str, text: str) -> float:
        query_terms = {term.lower() for term in re.findall(r"\w+", query) if len(term) > 2}
        if not query_terms:
            return 0.0
        text_lower = text.lower()
        overlap = sum(1 for term in query_terms if term in text_lower)
        return overlap / len(query_terms) * 10.0
