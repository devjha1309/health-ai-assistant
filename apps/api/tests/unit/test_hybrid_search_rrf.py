import pytest

from src.ai.rag.hybrid_search import reciprocal_rank_fusion


def test_rrf_fuses_shared_documents_higher() -> None:
    dense = ["doc-a", "doc-b", "doc-c"]
    sparse = ["doc-b", "doc-a", "doc-d"]
    fused = reciprocal_rank_fusion([dense, sparse])

    assert fused[0][0] in {"doc-a", "doc-b"}
    assert fused[0][1] > fused[-1][1]


def test_rrf_single_ranking() -> None:
    fused = reciprocal_rank_fusion([["doc-1", "doc-2", "doc-3"]])
    assert [doc_id for doc_id, _ in fused] == ["doc-1", "doc-2", "doc-3"]


def test_rrf_empty_rankings() -> None:
    assert reciprocal_rank_fusion([]) == []


def test_rrf_invalid_k() -> None:
    with pytest.raises(ValueError):
        reciprocal_rank_fusion([["doc-1"]], k=0)
