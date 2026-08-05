from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

import structlog
from langchain_core.messages import HumanMessage, SystemMessage
from src.infrastructure.ai.llm_factory import build_chat_model

from src.ai.rag.reranker import RankedHit
from src.config.settings import Settings, settings

if TYPE_CHECKING:
    from src.domain.interfaces.llm_provider import LLMProvider

logger = structlog.get_logger(__name__)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


@dataclass(slots=True)
class CompressedPassage:
    document_id: str
    text: str
    source: str | None = None
    page: int | None = None
    chunk_index: int | None = None


class ContextCompressor:
    """Extract query-relevant sentences from retrieved passages."""

    def __init__(
        self,
        *,
        model: str | None = None,
        api_key: str | None = None,
        use_llm: bool = True,
        max_sentences_per_doc: int = 4,
        llm_provider: LLMProvider | None = None,
        app_settings: Settings | None = None,
    ) -> None:
        self._settings = app_settings or settings
        self._use_llm = use_llm
        self._max_sentences_per_doc = max_sentences_per_doc
        self._llm_provider = llm_provider
        self._llm = build_chat_model(self._settings, temperature=0, model=model)
        if api_key:
            self._llm.openai_api_key = api_key

    async def compress(self, query: str, hits: list[RankedHit]) -> list[CompressedPassage]:
        if not hits:
            return []

        if self._use_llm:
            return await self._compress_with_llm(query, hits)
        return self._compress_heuristic(query, hits)

    def _compress_heuristic(self, query: str, hits: list[RankedHit]) -> list[CompressedPassage]:
        query_terms = {term.lower() for term in re.findall(r"\w+", query) if len(term) > 2}
        compressed: list[CompressedPassage] = []

        for hit in hits:
            sentences = _SENTENCE_SPLIT.split(hit.text.strip())
            scored_sentences: list[tuple[float, str]] = []
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                lower = sentence.lower()
                overlap = sum(1 for term in query_terms if term in lower)
                scored_sentences.append((overlap, sentence))

            scored_sentences.sort(key=lambda item: item[0], reverse=True)
            selected = [sentence for score, sentence in scored_sentences[: self._max_sentences_per_doc] if score > 0]
            if not selected:
                selected = [sentences[0]] if sentences else [hit.text[:500]]

            compressed.append(
                CompressedPassage(
                    document_id=hit.document_id,
                    text=" ".join(selected),
                    source=hit.source,
                    page=hit.page,
                    chunk_index=hit.chunk_index,
                )
            )
        return compressed

    async def _compress_with_llm(self, query: str, hits: list[RankedHit]) -> list[CompressedPassage]:
        compressed: list[CompressedPassage] = []
        for hit in hits:
            if self._llm_provider is not None:
                text = await self._llm_provider.generate(
                    prompt=f"Query: {query}\n\nPassage:\n{hit.text[:3000]}",
                    system=(
                        "Extract only the sentences from the passage that are directly relevant "
                        "to answering the query. Return plain text only, no commentary."
                    ),
                    temperature=0,
                )
            else:
                response = await self._llm.ainvoke(
                    [
                        SystemMessage(
                            content=(
                                "Extract only the sentences from the passage that are directly relevant "
                                "to answering the query. Return plain text only, no commentary."
                            )
                        ),
                        HumanMessage(content=f"Query: {query}\n\nPassage:\n{hit.text[:3000]}"),
                    ]
                )
                text = str(response.content).strip() or hit.text[:500]

            compressed.append(
                CompressedPassage(
                    document_id=hit.document_id,
                    text=text.strip() or hit.text[:500],
                    source=hit.source,
                    page=hit.page,
                    chunk_index=hit.chunk_index,
                )
            )
        return compressed
