"""Tests for the weighted recommender S = 0.4P + 0.4K + 0.2D."""
import pytest

from app.db.models import LearnerProfile, Resource
from app.profile.recommender import recommend, update_profile_after_task


def _resource(rid, discipline, level, kps, status="approved"):
    return Resource(
        id=rid, title=f"R{rid}", discipline=discipline, level=level,
        knowledge_points=kps, status=status,
    )


def _profile(discipline, level, weak_points):
    return LearnerProfile(
        username="alice", discipline=discipline, level=level,
        weak_points=weak_points, goals=["pass"],
    )


FIXTURE_RESOURCES = [
    _resource(1, "meteorology-geoscience", "foundation", ["atmosphere-basics", "weather-observation"]),
    _resource(2, "meteorology-geoscience", "advanced", ["atmosphere-basics"]),
    _resource(3, "information-engineering", "foundation", ["atmosphere-basics", "weather-observation"]),
    _resource(4, "information-engineering", "advanced", []),
]


def test_formula_exact_values():
    profile = _profile("meteorology-geoscience", "foundation", ["atmosphere-basics", "weather-observation"])
    results = recommend(profile, FIXTURE_RESOURCES, n=10)
    scores = {r.resource.id: r.score for r in results}
    assert scores[1] == pytest.approx(1.0)   # P=1, K=1, D=1
    assert scores[2] == pytest.approx(0.6)   # P=1, K=0.5, D=0
    assert scores[3] == pytest.approx(0.6)   # P=0, K=1, D=1
    assert scores[4] == pytest.approx(0.0)   # P=0, K=0, D=0
    breakdown = {r.resource.id: r.breakdown for r in results}
    assert breakdown[1] == {"P": 1.0, "K": 1.0, "D": 1.0}
    assert breakdown[2] == {"P": 1.0, "K": 0.5, "D": 0.0}


def test_ranking_sorted_descending():
    profile = _profile("meteorology-geoscience", "foundation", ["atmosphere-basics", "weather-observation"])
    results = recommend(profile, FIXTURE_RESOURCES, n=10)
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)
    assert results[0].resource.id == 1


def test_discipline_mismatch_scores_low():
    profile = _profile("meteorology-geoscience", "foundation", ["atmosphere-basics"])
    resources = [
        _resource(1, "meteorology-geoscience", "foundation", ["atmosphere-basics"]),
        _resource(2, "information-engineering", "foundation", ["atmosphere-basics"]),
    ]
    results = recommend(profile, resources)
    assert results[0].resource.id == 1
    assert results[1].resource.id == 2
    assert results[0].score > results[1].score


def test_difficulty_penalty_max_at_two_levels():
    profile = _profile("meteorology-geoscience", "foundation", ["atmosphere-basics"])
    resources = [
        _resource(1, "meteorology-geoscience", "foundation", ["atmosphere-basics"]),
        _resource(2, "meteorology-geoscience", "advanced", ["atmosphere-basics"]),
    ]
    results = recommend(profile, resources)
    by_id = {r.resource.id: r.breakdown["D"] for r in results}
    assert by_id[1] == 1.0
    assert by_id[2] == 0.0


def test_weak_points_empty_k_zero():
    profile = _profile("meteorology-geoscience", "foundation", [])
    resources = [
        _resource(1, "meteorology-geoscience", "foundation", ["atmosphere-basics"]),
        _resource(2, "meteorology-geoscience", "advanced", ["atmosphere-basics"]),
    ]
    results = recommend(profile, resources)
    by_id = {r.resource.id: r.breakdown["K"] for r in results}
    assert by_id[1] == 0.0
    assert by_id[2] == 0.0
    by_id_score = {r.resource.id: r.score for r in results}
    assert by_id_score[1] == pytest.approx(0.6)   # 0.4*1 + 0.2*1
    assert by_id_score[2] == pytest.approx(0.4)   # 0.4*1 + 0.2*0


def test_excludes_non_approved():
    profile = _profile("meteorology-geoscience", "foundation", ["atmosphere-basics"])
    resources = [
        _resource(1, "meteorology-geoscience", "foundation", ["atmosphere-basics"], status="pending"),
        _resource(2, "meteorology-geoscience", "foundation", ["atmosphere-basics"], status="approved"),
    ]
    results = recommend(profile, resources)
    assert [r.resource.id for r in results] == [2]


def test_weights_from_config():
    profile = _profile("meteorology-geoscience", "foundation", ["atmosphere-basics", "weather-observation"])
    results = recommend(profile, FIXTURE_RESOURCES, n=10, weights={"P": 0.5, "K": 0.5, "D": 0.0})
    scores = {r.resource.id: r.score for r in results}
    assert scores[1] == pytest.approx(1.0)   # 0.5*1 + 0.5*1
    assert scores[2] == pytest.approx(0.75)  # 0.5*1 + 0.5*0.5


def test_default_weights_match_config_defaults():
    from app.config import Settings

    profile = _profile("meteorology-geoscience", "foundation", ["atmosphere-basics", "weather-observation"])
    results = recommend(profile, FIXTURE_RESOURCES, n=10)
    scores = {r.resource.id: r.score for r in results}
    assert scores[1] == pytest.approx(
        Settings().rec_weights["P"] + Settings().rec_weights["K"] + Settings().rec_weights["D"]
    )


def test_update_profile_after_task_removes_covered_kps():
    profile = _profile("meteorology-geoscience", "foundation", ["atmosphere-basics", "weather-observation"])
    completed = _resource(9, "meteorology-geoscience", "foundation", ["atmosphere-basics"])
    updated = update_profile_after_task(profile, completed)
    assert updated.weak_points == ["weather-observation"]
    assert profile.weak_points == ["atmosphere-basics", "weather-observation"]  # original untouched


def test_update_profile_keeps_level_and_discipline():
    profile = _profile("meteorology-geoscience", "intermediate", ["atmosphere-basics"])
    completed = _resource(9, "meteorology-geoscience", "intermediate", ["other-kp"])
    updated = update_profile_after_task(profile, completed)
    assert updated.level == "intermediate"
    assert updated.discipline == "meteorology-geoscience"
    assert updated.weak_points == ["atmosphere-basics"]
