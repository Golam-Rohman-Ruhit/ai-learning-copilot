"""Tests for the Chroma-backed vector store with metadata filtering."""
import pytest

from app.kb.vector_store import VectorStore


class FakeEmbeddings:
    """Deterministic one-hot embeddings keyed on marker words."""

    @classmethod
    def name(cls) -> str:
        return "fake"

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config):
        return FakeEmbeddings()

    def supported_spaces(self) -> list[str]:
        return ["cosine"]

    def is_legacy(self) -> bool:
        return False

    def _embed_one(self, text: str):
        lowered = text.lower()
        if "alpha" in lowered:
            return [1.0, 0.0, 0.0]
        if "beta" in lowered:
            return [0.0, 1.0, 0.0]
        return [0.0, 0.0, 1.0]

    def __call__(self, input):
        return [self._embed_one(t) for t in input]

    def embed_query(self, input):
        return [self._embed_one(t) for t in input]


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    from app.config import Settings

    return VectorStore(Settings(), embedding_fn=FakeEmbeddings())


def _add(store, resource_id, title, discipline, level, status, texts):
    store.add_chunks(
        resource_id=resource_id,
        title=title,
        discipline=discipline,
        level=level,
        kps=["atmosphere-basics"],
        status=status,
        chunks=texts,
    )


def test_add_chunks_empty_kps_raises(store):
    with pytest.raises(ValueError):
        store.add_chunks(
            resource_id=1, title="T", discipline="meteorology-geoscience",
            level="foundation", kps=[], status="approved", chunks=["alpha text"],
        )


def test_add_and_search_roundtrip(store):
    _add(store, 1, "T1", "meteorology-geoscience", "foundation", "approved",
         ["alpha pressure systems", "beta cloud types"])
    hits = store.search("alpha query", k=2)
    assert hits
    assert hits[0].score > 0.9
    assert "alpha" in hits[0].text.lower()
    assert hits[0].metadata["resource_id"] == 1


def test_discipline_filter_excludes_other(store):
    _add(store, 1, "T1", "meteorology-geoscience", "foundation", "approved", ["alpha weather"])
    _add(store, 2, "T2", "information-engineering", "foundation", "approved", ["alpha code"])
    hits = store.search("alpha", discipline="information-engineering", k=5)
    assert hits
    assert all(h.metadata["discipline"] == "information-engineering" for h in hits)


def test_level_filter(store):
    _add(store, 1, "T1", "meteorology-geoscience", "foundation", "approved", ["alpha basics"])
    _add(store, 2, "T2", "meteorology-geoscience", "advanced", "approved", ["alpha advanced"])
    hits = store.search("alpha", discipline="meteorology-geoscience", level="advanced", k=5)
    assert hits
    assert all(h.metadata["level"] == "advanced" for h in hits)


def test_approved_only_filters_pending(store):
    _add(store, 1, "T1", "meteorology-geoscience", "foundation", "approved", ["alpha approved"])
    _add(store, 2, "T2", "meteorology-geoscience", "foundation", "pending", ["alpha pending"])
    hits = store.search("alpha", k=5)
    assert hits
    assert all(h.metadata["status"] == "approved" for h in hits)


def test_kp_filter_matches_any(store):
    store.add_chunks(
        resource_id=1, title="T1", discipline="meteorology-geoscience",
        level="foundation", kps=["atmosphere-basics"], status="approved",
        chunks=["alpha basics text"],
    )
    store.add_chunks(
        resource_id=2, title="T2", discipline="meteorology-geoscience",
        level="foundation", kps=["weather-observation"], status="approved",
        chunks=["alpha observation text"],
    )
    hits = store.search("alpha", discipline="meteorology-geoscience", kps=["atmosphere-basics"], k=5)
    assert hits
    assert all("atmosphere-basics" in h.metadata["kps"] for h in hits)


def test_delete_resource_removes_chunks(store):
    _add(store, 1, "T1", "meteorology-geoscience", "foundation", "approved", ["alpha keep"])
    _add(store, 2, "T2", "meteorology-geoscience", "foundation", "approved", ["alpha drop"])
    store.delete_resource(2)
    hits = store.search("alpha", k=5)
    assert hits
    assert all(h.metadata["resource_id"] == 1 for h in hits)


def test_empty_store_search_returns_empty(store):
    assert store.search("anything") == []


def test_no_match_query_returns_low_scores(store):
    _add(store, 1, "T1", "meteorology-geoscience", "foundation", "approved",
         ["alpha weather", "beta climate"])
    hits = store.search("zzz unrelated", k=5)
    assert hits
    assert all(h.score <= 0.3 for h in hits)
