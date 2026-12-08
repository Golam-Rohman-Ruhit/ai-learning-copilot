"""Tests for RAG generation: citations, abstention, level adaptation."""
import pytest

from app.kb.vector_store import ChunkHit
from app.llm.prompts import ABSTAIN_MESSAGE
from app.rag.generator import answer_question


class FakeStore:
    def __init__(self, hits):
        self._hits = hits
        self.calls = []

    def search(self, query, discipline=None, level=None, kps=None, k=5, approved_only=True):
        self.calls.append({"query": query, "discipline": discipline, "level": level})
        return self._hits


class FakeLLM:
    def __init__(self, answer="Answer citing [1]."):
        self.answer = answer
        self.calls = []

    def __call__(self, messages):
        self.calls.append(messages)
        return self.answer


def _hit(text, rid=1, score=0.9, chunk_index=0, kp="atmosphere-basics"):
    return ChunkHit(
        chunk_id=f"r{rid}-c{chunk_index}", text=text, score=score,
        metadata={"resource_id": rid, "title": f"T{rid}", "discipline": "meteorology-geoscience",
                  "level": "foundation", "kps": [kp], "chunk_index": chunk_index},
    )


def test_abstain_when_no_chunks():
    store = FakeStore([])
    llm = FakeLLM()
    result = answer_question(store, llm, "question", "meteorology-geoscience", "foundation")
    assert result.abstained is True
    assert result.text == ABSTAIN_MESSAGE
    assert result.citations == []
    assert llm.calls == []


def test_abstain_when_low_evidence():
    store = FakeStore([_hit("weak", score=0.05), _hit("weaker", score=0.04)])
    llm = FakeLLM()
    result = answer_question(store, llm, "question", "meteorology-geoscience", "foundation")
    assert result.abstained is True
    assert result.evidence_score < 0.30
    assert llm.calls == []


def test_answer_includes_citations_only_from_context():
    hits = [_hit("first chunk", rid=1, chunk_index=0), _hit("second chunk", rid=2, chunk_index=1)]
    store = FakeStore(hits)
    llm = FakeLLM()
    result = answer_question(store, llm, "question", "meteorology-geoscience", "foundation")
    assert result.abstained is False
    assert result.text == "Answer citing [1]."
    assert len(result.citations) == 2
    assert {c.resource_id for c in result.citations} == {1, 2}
    assert result.citations[0].text_excerpt == "first chunk"


def test_citation_carries_page_number():
    hits = [_hit("first chunk", rid=1, chunk_index=0)]
    hits[0].metadata["page"] = 42
    store = FakeStore(hits)
    llm = FakeLLM()
    result = answer_question(store, llm, "question", "meteorology-geoscience", "foundation")
    assert result.citations[0].page == 42


def test_evidence_score_is_mean_of_top3():
    hits = [_hit("a", score=0.9), _hit("b", score=0.8), _hit("c", score=0.7),
            _hit("d", score=0.6), _hit("e", score=0.5)]
    store = FakeStore(hits)
    llm = FakeLLM()
    result = answer_question(store, llm, "q", "meteorology-geoscience", "foundation", k=5)
    assert result.evidence_score == pytest.approx((0.9 + 0.8 + 0.7) / 3)


def test_prompt_varies_by_level():
    store = FakeStore([_hit("context")])
    llm = FakeLLM()
    answer_question(store, llm, "q", "meteorology-geoscience", "foundation")
    answer_question(store, llm, "q", "meteorology-geoscience", "advanced")
    system_f = llm.calls[0][0]["content"]
    system_a = llm.calls[1][0]["content"]
    assert "FOUNDATION" in system_f
    assert "ADVANCED" in system_a
    assert system_f != system_a


def test_latency_recorded():
    store = FakeStore([_hit("context")])
    llm = FakeLLM()
    result = answer_question(store, llm, "q", "meteorology-geoscience", "foundation")
    assert result.latency_ms > 0


def test_filtered_mode_passes_discipline_and_level():
    store = FakeStore([_hit("context")])
    llm = FakeLLM()
    answer_question(store, llm, "q", "information-engineering", "advanced", mode="filtered")
    call = store.calls[0]
    assert call["discipline"] == "information-engineering"
    assert call["level"] == "advanced"


class SplitStore:
    """Returns weak hits for kp-filtered queries, strong hits for plain queries."""

    def __init__(self, kp_hits, plain_hits):
        self._kp = kp_hits
        self._plain = plain_hits

    def search(self, query, discipline=None, level=None, kps=None, k=5, approved_only=True):
        return self._kp if kps else self._plain


def test_kp_filter_merges_plain_hits_to_avoid_false_abstention():
    store = SplitStore(
        kp_hits=[_hit("weak kp hit", score=0.1, rid=1)],
        plain_hits=[_hit("strong plain hit", score=0.8, rid=2)],
    )
    llm = FakeLLM()
    result = answer_question(
        store, llm, "q", "meteorology-geoscience", "foundation", kps=["atmosphere-basics"]
    )
    assert result.abstained is False
    assert result.evidence_score == pytest.approx((0.1 + 0.8) / 2)
    assert len(result.citations) == 2
    assert result.citations[0].text_excerpt == "strong plain hit"


def test_kp_matched_hits_rank_first():
    store = SplitStore(
        kp_hits=[_hit("kp matched", score=0.9, rid=1)],
        plain_hits=[_hit("kp matched", score=0.9, rid=2), _hit("plain", score=0.7, rid=3)],
    )
    llm = FakeLLM()
    result = answer_question(
        store, llm, "q", "meteorology-geoscience", "foundation", kps=["atmosphere-basics"]
    )
    assert result.citations[0].text_excerpt == "kp matched"
    assert len(result.citations) == 3


def test_level_filter_merges_discipline_wide_hits():
    """An advanced student asking a basic question must still reach basic chunks."""
    class LevelStore:
        def search(self, query, discipline=None, level=None, kps=None, k=5, approved_only=True):
            if level == "advanced":
                return [_hit("advanced chunk", score=0.5, rid=1)]
            return [_hit("foundation chunk with the answer", score=0.8, rid=2)]

    llm = FakeLLM()
    result = answer_question(LevelStore(), llm, "q", "meteorology-geoscience", "advanced")
    assert result.abstained is False
    assert result.evidence_score == pytest.approx((0.8 + 0.5) / 2)
    assert result.citations[0].text_excerpt == "foundation chunk with the answer"
