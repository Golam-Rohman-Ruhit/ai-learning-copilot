"""Tests for the Chroma-backed vector store with metadata filtering."""
import pytest

from app.kb.vector_store import BgeM3EmbeddingFunction, VectorStore
from tests.fakes import FakeEmbeddings


def test_auto_device_resolves_to_none():
    """torch.device('auto') is invalid — sentence-transformers wants None for auto-detect."""
    assert BgeM3EmbeddingFunction(device="auto")._resolve_device() is None
    assert BgeM3EmbeddingFunction(device="cpu")._resolve_device() == "cpu"
    assert BgeM3EmbeddingFunction(device="cuda")._resolve_device() == "cuda"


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


def test_add_chunks_records_pages(store):
    store.add_chunks(
        resource_id=8, title="Paged", discipline="meteorology-geoscience",
        level="foundation", kps=["atmosphere-basics"], status="approved",
        chunks=["alpha first page", "alpha second page"], pages=[1, 2],
    )
    hits = store.search("alpha", discipline="meteorology-geoscience", k=5)
    pages = {h.metadata.get("page", 0) for h in hits}
    assert 2 in pages  # the paged chunk carries its page
    assert 1 in pages


def test_add_chunks_empty_kps_raises(store):
    with pytest.raises(ValueError):
        store.add_chunks(
            resource_id=1, title="T", discipline="meteorology-geoscience",
            level="foundation", kps=[], status="approved", chunks=["alpha text"],
        )


class VariedEmbeddings(FakeEmbeddings):
    """Hash-varied embeddings — identical one-hot vectors degenerate HNSW."""

    @classmethod
    def name(cls) -> str:
        return "varied-fake"

    def _embed_one(self, text: str):
        import hashlib

        digest = hashlib.md5(text.encode("utf-8")).digest()
        vector = [b / 255.0 for b in digest[:8]]
        norm = sum(x * x for x in vector) ** 0.5
        return [x / norm for x in vector]


def test_add_chunks_exceeding_chroma_batch_limit(tmp_path, monkeypatch):
    """chromadb caps a single add at 5461 embeddings — big books must be batched."""
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    from app.config import Settings

    big_store = VectorStore(Settings(_env_file=None), embedding_fn=VariedEmbeddings())
    chunks = [f"batch chunk {i}" for i in range(6000)]
    added = big_store.add_chunks(
        resource_id=7, title="Huge Book", discipline="meteorology-geoscience",
        level="foundation", kps=["atmosphere-basics"], status="approved",
        chunks=chunks,
    )
    assert added == 6000
    hits = big_store.search("batch chunk 42", discipline="meteorology-geoscience", k=3)
    assert hits
    assert all(h.metadata["resource_id"] == 7 for h in hits)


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
