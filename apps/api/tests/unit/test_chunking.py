import pytest

from src.ai.rag.ingest import chunk_text


def test_chunk_text_splits_long_content() -> None:
    text = "word " * 200
    chunks = chunk_text(text)
    assert len(chunks) > 1
    assert all(len(chunk) <= 800 for chunk in chunks)


def test_chunk_text_preserves_content() -> None:
    text = "Nutrition is essential for health. " * 20
    chunks = chunk_text(text)
    joined = " ".join(chunks)
    assert "Nutrition" in joined
    assert "health" in joined


def test_chunk_text_empty_input() -> None:
    assert chunk_text("") == []
    assert chunk_text("   \n\t  ") == []
