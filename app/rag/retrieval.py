"""Retrieval service: baseline (vanilla vector) and filtered (tag-constrained) modes."""
from app.kb.vector_store import ChunkHit, VectorStore


def retrieve(
    store: VectorStore,
    question: str,
    discipline: str,
    level: str,
    kps: list[str] | None = None,
    k: int = 5,
    mode: str = "filtered",
) -> list[ChunkHit]:
    """Search the knowledge base.

    mode="baseline": plain vector search (vanilla RAG, Experiment A control).
    mode="filtered": discipline/level/knowledge-point constrained (tag-constrained RAG).
    """
    if mode == "baseline":
        return store.search(question, k=k)
    return store.search(question, discipline=discipline, level=level, kps=kps, k=k)
