"""Tests for Experiment A script robustness."""
from app.config import Settings
from app.kb.vector_store import ChunkHit
from scripts.eval_qa import run_rag


class BoomLLM:
    def __call__(self, messages):
        raise RuntimeError("boom")


class OKStore:
    def search(self, query, discipline=None, level=None, kps=None, k=5, approved_only=True):
        return [
            ChunkHit(
                chunk_id="r1-c0", text="alpha context", score=0.9,
                metadata={"resource_id": 1, "title": "T", "chunk_index": 0},
            )
        ]


def _item():
    return {
        "id": 1, "question": "alpha", "discipline": "meteorology-geoscience",
        "level": "foundation", "answerable": True, "gold_answer": "x",
        "gold_resources": ["T"],
    }


def test_run_rag_captures_llm_errors(monkeypatch):
    monkeypatch.delenv("ABSTAIN_THRESHOLD", raising=False)
    rows = run_rag(Settings(), BoomLLM(), OKStore(), {"T": 1}, [_item()], "filtered")
    assert len(rows) == 1
    assert rows[0]["judged"] == "ERROR"
    assert "ERROR" in rows[0]["answer"]


def test_run_rag_abstain_row_not_judged(monkeypatch):
    monkeypatch.setenv("ABSTAIN_THRESHOLD", "0.95")
    rows = run_rag(Settings(), BoomLLM(), OKStore(), {"T": 1}, [_item()], "filtered")
    assert len(rows) == 1
    assert rows[0]["abstained"] is True
    assert rows[0]["judged"] == "abstained"
