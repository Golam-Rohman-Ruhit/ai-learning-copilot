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


_QUERY_EXPANSION_PROMPT = (
    "Rewrite this question as one concise, descriptive statement that a "
    "textbook passage would contain. Output only the rewritten sentence.\n"
    "Question: {question}"
)


def _expand_query(llm, question: str) -> str | None:
    """Rewrite a short question into a descriptive query. None if unusable."""
    try:
        expanded = llm([
            {"role": "user", "content": _QUERY_EXPANSION_PROMPT.format(question=question)}
        ]).strip()
    except Exception:  # noqa: BLE001 — expansion is best-effort
        return None
    expanded = expanded.splitlines()[0][:200].strip()
    if not expanded or "Answer citing" in expanded or expanded == question:
        return None
    return expanded


def _referenced_chunks(answer: str) -> list[int]:
    """Chunk numbers referenced as [n] in the answer, deduplicated in order."""
    seen: list[int] = []
    for match in _CITE_MARKER.findall(answer):
        number = int(match)
        if number not in seen:
            seen.append(number)
    return seen


def _build_citations(hits: list) -> list[Citation]:
    return [
        Citation(
            resource_id=h.metadata["resource_id"],
            title=h.metadata["title"],
            chunk_index=h.metadata["chunk_index"],
            text_excerpt=h.text[:EXCERPT_LENGTH],
            page=h.metadata.get("page", 0),
        )
        for h in hits
    ]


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
            store, question, discipline, level=None, kps=None, k=max(k * 5, 50), mode=mode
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
    if _is_abstain_answer(answer) and len(question.split()) <= 8 and mode == "filtered":
        expanded = _expand_query(llm, question)
        if expanded:
            retry_hits = retrieve(store, expanded, discipline, level, kps=kps, k=k, mode=mode)
            retry_plain = retrieve(
                store, expanded, discipline, level=None, kps=None, k=max(k * 5, 50), mode=mode
            )
            seen = {h.chunk_id for h in retry_hits}
            retry_merged = retry_hits + [h for h in retry_plain if h.chunk_id not in seen]
            terms = [
                w for w in re.findall(r"[a-zA-Z]{3,}", expanded.lower())
                if w not in _QUERY_STOPWORDS
            ]
            for h in retry_merged:
                if h.metadata.get("level") == level:
                    h.score += LEVEL_MATCH_BOOST
                if terms and any(term in h.text.lower() for term in terms):
                    h.score += KEYWORD_BOOST
            retry_merged.sort(key=lambda h: h.score, reverse=True)
            retry_top = retry_merged[:k]
            if retry_top:
                retry_evidence = sum(h.score for h in retry_top[:3]) / len(retry_top[:3])
                retry_messages = build_qa_prompt(question, level, [h.text for h in retry_top])
                retry_answer = llm(retry_messages)
                latency_ms = (time.perf_counter() - start) * 1000
                if not _is_abstain_answer(retry_answer):
                    cited = _referenced_chunks(retry_answer)
                    cited_hits = [retry_top[i - 1] for i in cited if 1 <= i <= len(retry_top)]
                    if not cited_hits:
                        cited_hits = [retry_top[0]]
                    return QAResult(
                        text=retry_answer,
                        citations=_build_citations(cited_hits),
                        abstained=False,
                        evidence_score=retry_evidence,
                        mode=mode,
                        latency_ms=latency_ms,
                    )
    if _is_abstain_answer(answer):
        return QAResult(
            text=ABSTAIN_MESSAGE, citations=[], abstained=True,
            evidence_score=evidence_score, mode=mode, latency_ms=latency_ms,
        )
    cited_indices = _referenced_chunks(answer)
    cited_hits = [hits[i - 1] for i in cited_indices if 1 <= i <= len(hits)]
    if not cited_hits:
        cited_hits = [hits[0]]
    return QAResult(
        text=answer, citations=_build_citations(cited_hits), abstained=False,
        evidence_score=evidence_score, mode=mode, latency_ms=latency_ms,
    )
