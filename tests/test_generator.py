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
    assert len(result.citations) == 1  # only the referenced [1] becomes a citation
    assert result.citations[0].resource_id == 1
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
    # all fixtures are foundation-level and the request is foundation -> +0.10 boost each
    assert result.evidence_score == pytest.approx((1.0 + 0.9 + 0.8) / 3)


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


def test_model_generated_abstention_is_detected():
    """If the LLM answers with the abstain message, abstained must be True."""
    from app.llm.prompts import ABSTAIN_MESSAGE

    store = FakeStore([_hit("context", score=0.9)])
    llm = FakeLLM(answer=ABSTAIN_MESSAGE.splitlines()[0])
    result = answer_question(store, llm, "q", "meteorology-geoscience", "foundation")
    assert result.abstained is True
    assert result.citations == []


def test_citations_match_referenced_chunks_only():
    """Retrieved != cited. Only chunks referenced as [n] become citations."""
    store = FakeStore([
        _hit("first chunk", rid=1, chunk_index=0),
        _hit("second chunk", rid=2, chunk_index=1),
        _hit("third chunk", rid=3, chunk_index=2),
    ])
    llm = FakeLLM(answer="The answer is X [1] and Y [3].")
    result = answer_question(store, llm, "q", "meteorology-geoscience", "foundation")
    assert [c.resource_id for c in result.citations] == [1, 3]


def test_citations_fallback_when_no_markers():
    """No [n] markers in the answer -> fall back to the top hit only."""
    store = FakeStore([_hit("first chunk", rid=1, chunk_index=0)])
    llm = FakeLLM(answer="An answer without citations.")
    result = answer_question(store, llm, "q", "meteorology-geoscience", "foundation")
    assert [c.resource_id for c in result.citations] == [1]


def test_short_question_abstention_triggers_query_expansion_retry():
    """Short questions embed poorly; on model abstention, expand and retry once."""
    from app.llm.prompts import ABSTAIN_MESSAGE

    queries = []

    class ExpandingStore:
        def search(self, query, discipline=None, level=None, kps=None, k=10, approved_only=True):
            queries.append(query)
            if "relies on ice crystals" in query:
                return [_hit("the Bergeron process relies on ice crystals", score=0.7, rid=1)]
            return [_hit("noise", score=0.5, rid=2)]

    class ExpandingLLM:
        def __init__(self):
            self.generations = 0

        def __call__(self, messages):
            content = str(messages)
            if "Rewrite" in content:
                return "the Bergeron process relies on ice crystals"
            self.generations += 1
            if self.generations == 1:
                return ABSTAIN_MESSAGE.splitlines()[0]
            return "The Bergeron process relies on ice crystals [1]."

    result = answer_question(ExpandingStore(), ExpandingLLM(),
                             "What is the Bergeron process?",
                             "meteorology-geoscience", "foundation")
    assert result.abstained is False
    assert result.citations and result.citations[0].resource_id == 1
    assert any("relies on ice crystals" in q for q in queries)


def test_keyword_chunk_at_tail_of_candidates_is_promoted():
    """The exact-match chunk may rank beyond k — widen candidates, then boost."""
    class DeepStore:
        def search(self, query, discipline=None, level=None, kps=None, k=10, approved_only=True):
            noise = [_hit(f"noise {i}", score=0.43, rid=100 + i) for i in range(9)]
            keyword = _hit("the Bergeron process relies on ice crystals", score=0.42, rid=1)
            return noise + [keyword]

    llm = FakeLLM()
    result = answer_question(DeepStore(), llm, "What is the Bergeron process?",
                             "meteorology-geoscience", "foundation")
    context = llm.calls[0][1]["content"]
    assert "[1] the Bergeron process relies" in context  # promoted to the top


def test_keyword_boost_promotes_exact_match():
    """On a noisy corpus the chunk containing the question's key term must win."""
    class NoiseStore:
        def search(self, query, discipline=None, level=None, kps=None, k=10, approved_only=True):
            return [
                _hit("irrelevant noisy content", score=0.43, rid=2),
                _hit("the Bergeron process relies on ice crystals", score=0.42, rid=1),
            ]

    llm = FakeLLM()
    result = answer_question(NoiseStore(), llm, "What is the Bergeron process?",
                             "meteorology-geoscience", "foundation")
    context = llm.calls[0][1]["content"]
    assert "[1] the Bergeron process relies" in context  # keyword chunk ranks first


def test_level_matched_chunks_survive_merge():
    """Score-only merging can crowd level-matched chunks out of top-5 — boosted."""
    class LevelSplitStore:
        def search(self, query, discipline=None, level=None, kps=None, k=5, approved_only=True):
            if level == "advanced":
                hit = _hit("level-matched", score=0.60, rid=1)
                hit.metadata["level"] = "advanced"
                return [hit]
            return [
                _hit("other-level a", score=0.90, rid=2),
                _hit("other-level b", score=0.85, rid=3),
                _hit("other-level c", score=0.80, rid=4),
                _hit("other-level d", score=0.75, rid=5),
                _hit("other-level e", score=0.70, rid=6),
            ]

    llm = FakeLLM()
    result = answer_question(LevelSplitStore(), llm, "q", "meteorology-geoscience", "advanced", k=5)
    context = llm.calls[0][1]["content"]
    assert "level-matched" in context  # the boosted chunk must stay in the top-5 context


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
    assert result.evidence_score == pytest.approx((0.2 + 0.9) / 2)  # both boosted +0.10
    assert len(result.citations) == 1  # FakeLLM cites [1] only -> top hit after merge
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
    assert len(result.citations) == 1


def test_level_filter_merges_discipline_wide_hits():
    """An advanced student asking a basic question must still reach basic chunks."""
    class LevelStore:
        def search(self, query, discipline=None, level=None, kps=None, k=5, approved_only=True):
            if level == "advanced":
                hit = _hit("advanced chunk", score=0.5, rid=1)
                hit.metadata["level"] = "advanced"
                return [hit]
            return [_hit("foundation chunk with the answer", score=0.8, rid=2)]

    llm = FakeLLM()
    result = answer_question(LevelStore(), llm, "q", "meteorology-geoscience", "advanced")
    assert result.abstained is False
    assert result.evidence_score == pytest.approx((0.8 + 0.5 + 0.10) / 2)  # level boost included
    assert result.citations[0].text_excerpt == "foundation chunk with the answer"
