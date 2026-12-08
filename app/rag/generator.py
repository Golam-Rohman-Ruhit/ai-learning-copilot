"""RAG answer generation with citations, evidence gating, and abstention."""
import time
from dataclasses import dataclass
from typing import Callable

from app.config import Settings
from app.kb.vector_store import ChunkHit
from app.llm.prompts import ABSTAIN_MESSAGE, build_qa_prompt
from app.rag.retrieval import retrieve

EXCERPT_LENGTH = 120


@dataclass
class Citation:
    resource_id: int
    title: str
    chunk_index: int
    text_excerpt: str
    page: int = 0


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
    k: int = 5,
    mode: str = "filtered",
    settings: Settings | None = None,
) -> QAResult:
    """Retrieve evidence, gate on evidence strength, generate with citations, or abstain."""
    settings = settings or Settings()
    start = time.perf_counter()
    hits = retrieve(store, question, discipline, level, kps=kps, k=k, mode=mode)
    if mode == "filtered":
        # Discipline is a HARD filter; level and weak-point KPs rank first via the
        # constrained query, but discipline-wide hits fill in and everything is
        # score-sorted — otherwise a basic question would wrongly abstain for an
        # advanced student just because the answer sits in foundation materials.
        plain_hits = retrieve(store, question, discipline, level=None, kps=None, k=k, mode=mode)
        seen_ids = {h.chunk_id for h in hits}
        merged = hits + [h for h in plain_hits if h.chunk_id not in seen_ids]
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
    citations = [
        Citation(
            resource_id=h.metadata["resource_id"],
            title=h.metadata["title"],
            chunk_index=h.metadata["chunk_index"],
            text_excerpt=h.text[:EXCERPT_LENGTH],
            page=h.metadata.get("page", 0),
        )
        for h in hits
    ]
    return QAResult(
        text=answer, citations=citations, abstained=False,
        evidence_score=evidence_score, mode=mode, latency_ms=latency_ms,
    )
