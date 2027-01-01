"""2026-12-04 五问实测：k=-1 曾返回「除最后一条外的全部」，空问题曾返回 3 条任意块。"""
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hybrid"))
import hybrid_rag  # noqa: E402


@pytest.fixture(scope="module")
def retriever():
    cfg, _ = hybrid_rag.load_config()
    return hybrid_rag.HybridRetriever(cfg)


def test_negative_k_is_rejected(retriever):
    with pytest.raises(ValueError, match="top_k must be >= 0"):
        retriever.retrieve("RAG 由哪几部分组成", k=-1)


def test_zero_k_returns_nothing(retriever):
    assert retriever.retrieve("RAG 由哪几部分组成", k=0) == []


def test_empty_query_returns_nothing(retriever):
    assert retriever.retrieve("   ") == []
