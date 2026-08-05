from src.ai.rag.attribution import CitationFormatter
from src.ai.rag.types import RetrievedChunk


def test_rag_attribution_includes_source_metadata() -> None:
    chunks = [
        RetrievedChunk(
            document_id="doc-1",
            source="Original Health Nutrition Knowledge Base",
            page=12,
            score=0.92,
            text="Balanced meals should include protein, fiber, and healthy fats.",
            chunk_index=0,
        )
    ]
    formatter = CitationFormatter(chunks)
    footer = formatter.sources_footer()
    assert "Original Health Nutrition Knowledge Base" in footer
    assert "p. 12" in footer


def test_rag_attribution_ensures_citations() -> None:
    chunks = [
        RetrievedChunk(
            document_id="doc-2",
            source="Nutrition Basics",
            page=None,
            score=0.8,
            text="Hydration supports metabolism.",
            chunk_index=0,
        )
    ]
    bundle = CitationFormatter(chunks).format_with_required_citations("Drink water daily.")
    assert "[1]" in bundle.answer
    assert "Nutrition Basics" in bundle.answer
    assert len(bundle.citations) == 1
