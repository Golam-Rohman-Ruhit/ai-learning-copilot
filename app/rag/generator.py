"""RAG answer generation with citations, evidence gating, and abstention."""
import re
import time
from dataclasses import dataclass
from typing import Callable

from app.config import Settings
from app.kb.vector_store import ChunkHit
from app.llm.prompts import ABSTAIN_MESSAGE, build_qa_prompt
from app.rag.retrieval import retrieve

EXCERPT_LENGTH = 120
LEVEL_MATCH_BOOST = 0.10
KEYWORD_BOOST = 0.15
_ABSTAIN_EN_PREFIX = ABSTAIN_MESSAGE.splitlines()[0][:60]
_CITE_MARKER = re.compile(r"\[(\d+)\]")
_QUERY_STOPWORDS = {
    "what", "is", "are", "the", "a", "an", "of", "in", "on", "to", "and",
    "how", "why", "does", "do", "did", "which", "can", "you", "explain",
    "describe", "name", "list", "define", "with", "for", "about", "it",
    "that", "this", "mean", "means", "process",
}


@dataclass
class Citation:
    resource_id: int
    title: str
    chunk_index: int
    text_excerpt: str
    page: int = 0


def _is_abstain_answer(answer: str) -> bool:
    """Model-generated abstentions: the LLM echoed the abstain message."""
    return answer.strip().startswith(_ABSTAIN_EN_PREFIX)


def _referenced_chunks(answer: str) -> list[int]:
    """Chunk numbers referenced as [n] in the answer, deduplicated in order."""
    seen: list[int] = []
    for match in _CITE_MARKER.findall(answer):
        number = int(match)
        if number not in seen:
            seen.append(number)
    return seen


@dataclass
class QAResult:
    text: str
    citations: list[Citation]
    abstained: bool
    evidence_score: float
    mode: str
    latency_ms: float


def answer_question(
    store,
    llm: Callable[[list[dict]], str],
    question: str,
    discipline: str,
    level: str,
    kps: list[str] | None = None,
    k: int = 10,  # wide context: on a 200k-chunk corpus the right passage often ranks 5-15
    mode: str = "filtered",
    settings: Settings | None = None,
) -> QAResult:
    """Retrieve evidence, gate on evidence strength, generate with citations, or abstain."""
    settings = settings or Settings()
    start = time.perf_counter()
    hits = retrieve(store, question, discipline, level, kps=kps, k=k, mode=mode)
    if mode == "filtered":
        # Discipline is a HARD filter; level and weak-point KPs rank first via the
        # constrained query, but discipline-wide hits fill in — otherwise a basic
        # question would wrongly abstain for an advanced student. Level-matched
        # chunks get a boost so supplements cannot crowd them out of the top-k.
        plain_hits = retrieve(
            store, question, discipline, level=None, kps=None, k=max(k * 2, 20), mode=mode
        )
        seen_ids = {h.chunk_id for h in hits}
        merged = hits + [h for h in plain_hits if h.chunk_id not in seen_ids]
        terms = [
            w for w in re.findall(r"[a-zA-Z]{3,}", question.lower())
            if w not in _QUERY_STOPWORDS
        ]
        for h in merged:
            if h.metadata.get("level") == level:
                h.score += LEVEL_MATCH_BOOST
            if terms and any(term in h.text.lower() for term in terms):
                h.score += KEYWORD_BOOST
        merged.sort(key=lambda h: h.score, reverse=True)
        hits = merged[:k]
    if not hits:
        latency_ms = (time.perf_counter() - start) * 1000
        return QAResult(
            text=ABSTAIN_MESSAGE, citations=[], abstained=True,
            evidence_score=0.0, mode=mode, latency_ms=latency_ms,
        )
    top3 = hits[:3]
    evidence_score = sum(h.score for h in top3) / len(top3)
    if evidence_score < settings.abstain_threshold:
        latency_ms = (time.perf_counter() - start) * 1000
        return QAResult(
            text=ABSTAIN_MESSAGE, citations=[], abstained=True,
            evidence_score=evidence_score, mode=mode, latency_ms=latency_ms,
        )
    messages = build_qa_prompt(question, level, [h.text for h in hits])
    answer = llm(messages)
    latency_ms = (time.perf_counter() - start) * 1000  # full response time incl. generation
    if _is_abstain_answer(answer):
        return QAResult(
            text=ABSTAIN_MESSAGE, citations=[], abstained=True,
            evidence_score=evidence_score, mode=mode, latency_ms=latency_ms,
        )
    cited_indices = _referenced_chunks(answer)
    cited_hits = [hits[i - 1] for i in cited_indices if 1 <= i <= len(hits)]
    if not cited_hits:
        cited_hits = [hits[0]]
    citations = [
        Citation(
            resource_id=h.metadata["resource_id"],
            title=h.metadata["title"],
            chunk_index=h.metadata["chunk_index"],
            text_excerpt=h.text[:EXCERPT_LENGTH],
            page=h.metadata.get("page", 0),
        )
        for h in cited_hits
    ]
    return QAResult(
        text=answer, citations=citations, abstained=False,
        evidence_score=evidence_score, mode=mode, latency_ms=latency_ms,
    )
