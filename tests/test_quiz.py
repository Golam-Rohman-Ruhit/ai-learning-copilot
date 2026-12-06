"""Tests for the diagnostic quiz and rule-based learner profile."""
import pytest

from app.profile.quiz import (
    QuizResult,
    build_profile,
    get_quiz_questions,
    score_quiz,
)


@pytest.fixture
def meteo_questions():
    return get_quiz_questions("meteorology-geoscience")


@pytest.fixture
def info_questions():
    return get_quiz_questions("information-engineering")


def test_quiz_total_within_brief_range():
    total = len(get_quiz_questions("meteorology-geoscience")) + len(
        get_quiz_questions("information-engineering")
    )
    assert 10 <= total <= 15
    assert len(get_quiz_questions("meteorology-geoscience")) >= 5
    assert len(get_quiz_questions("information-engineering")) >= 5


def test_questions_do_not_leak_correct_answers(meteo_questions):
    for q in meteo_questions:
        assert "correct_index" not in q
        assert len(q["options"]) == 4
        assert q["id"] > 0


def test_score_all_correct(meteo_questions):
    from app.profile.quiz import _load_full_questions

    full = _load_full_questions()
    answers = [
        {"question_id": q["id"], "selected_index": q["correct_index"]}
        for q in full
        if q["discipline"] == "meteorology-geoscience"
    ]
    result = score_quiz("meteorology-geoscience", answers)
    assert result.score == pytest.approx(1.0)


def test_unanswered_counts_wrong(info_questions):
    from app.profile.quiz import _load_full_questions

    first = [q for q in _load_full_questions()
             if q["discipline"] == "information-engineering"][0]
    answers = [{"question_id": first["id"], "selected_index": first["correct_index"]}]
    result = score_quiz("information-engineering", answers)
    total = len(info_questions)
    assert result.score == pytest.approx(1 / total)


def test_per_kp_breakdown(meteo_questions):
    from app.profile.quiz import _load_full_questions

    full = _load_full_questions()
    answers = [
        {"question_id": q["id"], "selected_index": q["correct_index"]}
        for q in full
        if q["discipline"] == "meteorology-geoscience"
    ]
    result = score_quiz("meteorology-geoscience", answers)
    assert result.per_kp_total
    for kp, correct in result.per_kp_correct.items():
        assert result.per_kp_total[kp] >= correct


@pytest.mark.parametrize("score,expected_level", [
    (0.79, "intermediate"),
    (0.80, "advanced"),
    (0.49, "foundation"),
    (0.50, "intermediate"),
])
def test_level_thresholds_boundaries(score, expected_level):
    qr = QuizResult(score=score, per_kp_correct={}, per_kp_total={})
    profile = build_profile("alice", "meteorology-geoscience", ["pass"], qr)
    assert profile.level == expected_level


def test_weak_points_rule():
    qr = QuizResult(
        score=0.5,
        per_kp_correct={"atmosphere-basics": 2, "weather-observation": 0},
        per_kp_total={"atmosphere-basics": 2, "weather-observation": 2},
    )
    profile = build_profile("alice", "meteorology-geoscience", ["pass"], qr)
    assert "weather-observation" in profile.weak_points
    assert "atmosphere-basics" not in profile.weak_points


def test_weak_points_lowest_when_all_above_threshold():
    qr = QuizResult(
        score=0.9,
        per_kp_correct={"atmosphere-basics": 2, "weather-observation": 2},
        per_kp_total={"atmosphere-basics": 2, "weather-observation": 3},
    )
    profile = build_profile("alice", "meteorology-geoscience", ["pass"], qr)
    assert profile.weak_points == ["weather-observation"]


def test_duplicate_answers_counted_once():
    from app.profile.quiz import _load_full_questions

    first = [q for q in _load_full_questions()
             if q["discipline"] == "information-engineering"][0]
    answers = [
        {"question_id": first["id"], "selected_index": first["correct_index"]},
        {"question_id": first["id"], "selected_index": first["correct_index"]},
        {"question_id": first["id"], "selected_index": first["correct_index"]},
    ]
    result = score_quiz("information-engineering", answers)
    total = len(get_quiz_questions("information-engineering"))
    assert result.score == pytest.approx(1 / total)
    assert result.per_kp_correct[first["knowledge_point"]] == 1


def test_perfect_score_has_no_weak_points():
    qr = QuizResult(
        score=1.0,
        per_kp_correct={"atmosphere-basics": 2, "weather-observation": 2},
        per_kp_total={"atmosphere-basics": 2, "weather-observation": 2},
    )
    profile = build_profile("alice", "meteorology-geoscience", ["pass"], qr)
    assert profile.weak_points == []


def test_empty_quiz_returns_foundation():
    qr = QuizResult(score=0.0, per_kp_correct={}, per_kp_total={})
    profile = build_profile("alice", "meteorology-geoscience", ["pass"], qr)
    assert profile.level == "foundation"
    assert profile.weak_points == []


def test_profile_carries_fields():
    qr = QuizResult(
        score=0.6,
        per_kp_correct={"python-basics": 1},
        per_kp_total={"python-basics": 2},
    )
    profile = build_profile("bob", "information-engineering", ["learn AI"], qr)
    assert profile.username == "bob"
    assert profile.discipline == "information-engineering"
    assert profile.goals == ["learn AI"]
    assert profile.quiz_score == pytest.approx(0.6)
