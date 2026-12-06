"""Tests for automatic metadata suggestion (discipline/level/KPs)."""
from app.kb.auto_tag import suggest_tags
from app.kb.vector_store import ChunkHit

METEO_TEXT = (
    "The atmosphere and weather systems: air pressure, wind, clouds, temperature, "
    "humidity and precipitation. Weather forecasting uses radar and satellite data."
)
INFO_TEXT = (
    "Machine learning with python: training neural network models with gradient "
    "descent, transformer attention embeddings and retrieval augmented generation."
)


def _hit(text, discipline, level, kps, score):
    return ChunkHit(
        chunk_id="c", text=text, score=score,
        metadata={"discipline": discipline, "level": level, "kps": kps},
    )


class VoteStore:
    def search(self, query, discipline=None, level=None, kps=None, k=5, approved_only=True):
        return self.hits


def test_suggest_tags_uses_store_votes():
    store = VoteStore()
    store.hits = [
        _hit("x", "meteorology-geoscience", "intermediate", ["synoptic-patterns"], 0.8),
        _hit("x", "meteorology-geoscience", "intermediate", ["atmospheric-physics"], 0.7),
        _hit("x", "information-engineering", "foundation", ["python-basics"], 0.2),
    ]
    tags = suggest_tags("some weather question", store=store)
    assert tags["discipline"] == "meteorology-geoscience"
    assert tags["level"] == "intermediate"
    assert "synoptic-patterns" in tags["knowledge_points"]


def test_suggest_tags_keyword_fallback_empty_store():
    meteo = suggest_tags(METEO_TEXT, store=None)
    assert meteo["discipline"] == "meteorology-geoscience"
    assert meteo["level"] == "foundation"
    assert meteo["knowledge_points"]
    info = suggest_tags(INFO_TEXT, store=None)
    assert info["discipline"] == "information-engineering"


def test_suggest_tags_empty_text_returns_none_discipline():
    tags = suggest_tags("zzz qqq www", store=None)
    assert tags["discipline"] is None
