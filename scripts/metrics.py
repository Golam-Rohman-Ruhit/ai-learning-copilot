"""Evaluation metrics for Experiments A and B."""


def recall_at_k(pred_ids: list, gold_ids: list, k: int = 5) -> float:
    """Fraction of gold items appearing in the top-k predictions."""
    gold = set(gold_ids)
    if not gold:
        return 0.0
    return len(set(pred_ids[:k]) & gold) / len(gold)


def precision_at_k(pred_ids: list, relevant_ids: list, k: int = 5) -> float:
    """Fraction of top-k predictions that are relevant."""
    if k <= 0 or not pred_ids:
        return 0.0
    relevant = set(relevant_ids)
    return len(set(pred_ids[:k]) & relevant) / k


def citation_accuracy(citations: list[dict], gold_sources: set) -> float:
    """Fraction of cited resources that are among the gold sources."""
    if not citations:
        return 0.0
    cited = {c["resource_id"] for c in citations}
    return len(cited & gold_sources) / len(cited)


def mean_latency(latencies: list[float]) -> float:
    """Mean latency in milliseconds; 0.0 for an empty list."""
    if not latencies:
        return 0.0
    return sum(latencies) / len(latencies)
