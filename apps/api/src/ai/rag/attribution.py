from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.ai.rag.types import RetrievedChunk

_CITATION_PATTERN = re.compile(r"\[(\d+)\]")


@dataclass(slots=True)
class Citation:
    index: int
    source: str
    page: int | None = None
    document_id: str | None = None
    text_preview: str = ""


@dataclass(slots=True)
class CitationBundle:
    answer: str
    citations: list[Citation] = field(default_factory=list)

    @property
    def citation_map(self) -> dict[int, Citation]:
        return {citation.index: citation for citation in self.citations}


class CitationFormatter:
    """Format inline citations and source attribution for RAG answers."""

    def __init__(self, chunks: list[RetrievedChunk]) -> None:
        self._chunks = chunks
        self._citations = [
            Citation(
                index=index,
                source=chunk.source,
                page=chunk.page,
                document_id=chunk.document_id,
                text_preview=chunk.text[:240],
            )
            for index, chunk in enumerate(chunks, start=1)
        ]

    @property
    def citations(self) -> list[Citation]:
        return self._citations

    def context_block(self) -> str:
        lines: list[str] = []
        for citation in self._citations:
            page = f", page {citation.page}" if citation.page else ""
            lines.append(f"[{citation.index}] Source: {citation.source}{page}\n{citation.text_preview}")
        return "\n\n".join(lines)

    def sources_footer(self) -> str:
        lines = ["Sources:"]
        for citation in self._citations:
            page = f", p. {citation.page}" if citation.page else ""
            lines.append(f"[{citation.index}] {citation.source}{page}")
        return "\n".join(lines)

    def ensure_citations(self, answer: str) -> str:
        if not self._citations:
            return answer

        used = {int(match.group(1)) for match in _CITATION_PATTERN.finditer(answer)}
        if used:
            return f"{answer.rstrip()}\n\n{self.sources_footer()}"

        cited_answer = f"{answer.rstrip()} [1]"
        return f"{cited_answer}\n\n{self.sources_footer()}"

    def format_with_required_citations(self, answer: str) -> CitationBundle:
        formatted = self.ensure_citations(answer)
        return CitationBundle(answer=formatted, citations=self._citations)


def format_answer_with_citations(answer: str, chunks: list[RetrievedChunk]) -> CitationBundle:
    return CitationFormatter(chunks).format_with_required_citations(answer)
