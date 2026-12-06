"""Tests that the evaluation datasets meet the brief's requirements."""
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = PROJECT_ROOT / "data" / "eval"


def _load(name):
    with (EVAL_DIR / name).open(encoding="utf-8") as fh:
        return json.load(fh)


def test_qa_testset_size_and_coverage():
    testset = _load("qa_testset.json")
    assert 60 <= len(testset) <= 100
    unanswerable = [q for q in testset if not q["answerable"]]
    assert len(unanswerable) >= 8
    answerable = [q for q in testset if q["answerable"]]
    disciplines = {q["discipline"] for q in answerable}
    assert disciplines == {"meteorology-geoscience", "information-engineering"}
    for discipline in disciplines:
        for level in ("foundation", "intermediate", "advanced"):
            assert any(
                q["discipline"] == discipline and q["level"] == level for q in answerable
            ), f"missing {discipline}/{level}"
    for q in answerable:
        assert q["gold_resources"], f"answerable question {q['id']} has no gold resources"
        assert q["gold_answer"].strip()


def test_profiles_at_least_12_with_labels():
    profiles = _load("profiles.json")
    assert len(profiles) >= 12
    for p in profiles:
        assert p["name"]
        assert p["discipline"] in {"meteorology-geoscience", "information-engineering"}
        assert p["level"] in {"foundation", "intermediate", "advanced"}
        assert p["relevant_titles"], f"profile {p['name']} has no teacher labels"
