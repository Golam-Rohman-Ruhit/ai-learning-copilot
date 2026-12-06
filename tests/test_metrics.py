"""Tests for evaluation metrics."""
from scripts.metrics import citation_accuracy, mean_latency, precision_at_k, recall_at_k


def test_recall_at_5():
    assert recall_at_k([1, 2, 3, 4, 5], [2, 9], k=5) == 0.5
    assert recall_at_k([1, 2, 3, 4, 5], [1, 2, 3], k=2) == 2 / 3
    assert recall_at_k([1, 2, 3], [7], k=5) == 0.0


def test_recall_empty_gold_is_zero():
    assert recall_at_k([1, 2, 3], [], k=5) == 0.0


def test_precision_at_5():
    assert precision_at_k([1, 2, 3, 4, 5], [2, 3, 9], k=5) == 0.4
    assert precision_at_k([1, 2], [1, 2, 3, 4, 5], k=5) == 0.4
    assert precision_at_k([], [1], k=5) == 0.0


def test_citation_accuracy():
    citations = [{"resource_id": 1}, {"resource_id": 3}]
    assert citation_accuracy(citations, {1, 2}) == 0.5
    assert citation_accuracy([], {1}) == 0.0


def test_mean_latency():
    assert mean_latency([100.0, 200.0, 300.0]) == 200.0
    assert mean_latency([]) == 0.0
