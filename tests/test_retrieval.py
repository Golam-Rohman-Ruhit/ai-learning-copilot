"""Tests for the retrieval service (baseline vs filtered modes)."""
from app.rag.retrieval import retrieve
from app.kb.vector_store import ChunkHit


class RecordingStore:
    """Fake store that records search parameters and returns canned hits."""

    def __init__(self, hits):
        self._hits = hits
        self.calls = []

    def search(self, query, discipline=None, level=None, kps=None, k=5, approved_only=True):
        self.calls.append({
            "query": query, "discipline": discipline, "level": level,
            "kps": kps, "k": k, "approved_only": approved_only,
        })
        return self._hits


def _hit(text, discipline="meteorology-geoscience", level="foundation"):
    return ChunkHit(
        chunk_id="r1-c0", text=text, score=0.8,
        metadata={"resource_id": 1, "title": "T", "discipline": discipline,
                  "level": level, "kps": ["atmosphere-basics"], "chunk_index": 0},
    )


def test_baseline_ignores_filters():
    store = RecordingStore([_hit("alpha")])
    hits = retrieve(store, "question", "information-engineering", "advanced",
                    kps=["rag-systems"], k=3, mode="baseline")
    assert len(hits) == 1
    call = store.calls[0]
    assert call["discipline"] is None
    assert call["level"] is None
    assert call["kps"] is None
    assert call["k"] == 3


def test_filtered_applies_discipline_level():
    store = RecordingStore([_hit("alpha")])
    hits = retrieve(store, "question", "meteorology-geoscience", "intermediate",
                    kps=["synoptic-patterns"], k=5, mode="filtered")
    assert len(hits) == 1
    call = store.calls[0]
    assert call["discipline"] == "meteorology-geoscience"
    assert call["level"] == "intermediate"
    assert call["kps"] == ["synoptic-patterns"]
    assert call["approved_only"] is True


def test_filtered_is_default_mode():
    store = RecordingStore([_hit("alpha")])
    retrieve(store, "question", "meteorology-geoscience", "foundation")
    call = store.calls[0]
    assert call["discipline"] == "meteorology-geoscience"
