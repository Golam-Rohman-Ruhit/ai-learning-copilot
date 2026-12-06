"""Tests for the tag dictionary and metadata validation."""
from app.kb.tags import TAG_DICT, validate_tags

ALL_LEVELS = {"foundation", "intermediate", "advanced"}


def test_seed_dict_covers_2x3():
    assert {"meteorology-geoscience", "information-engineering"} <= set(TAG_DICT)
    for discipline in ("meteorology-geoscience", "information-engineering"):
        assert ALL_LEVELS <= set(TAG_DICT[discipline])
        for level in ALL_LEVELS:
            assert TAG_DICT[discipline][level], f"{discipline}/{level} has no knowledge points"


def test_mathematics_discipline_present():
    """The 4-group extension interface: mathematics is the third discipline."""
    assert "mathematics" in TAG_DICT
    assert ALL_LEVELS <= set(TAG_DICT["mathematics"])
    ok, errors, _ = validate_tags("mathematics", "intermediate", ["calculus"])
    assert ok is True
    assert not errors


def test_unknown_discipline_rejected():
    ok, errors, warnings = validate_tags("chemistry", "foundation", ["python-basics"])
    assert ok is False
    assert errors
    assert not warnings


def test_unknown_level_rejected():
    ok, errors, warnings = validate_tags("information-engineering", "expert", ["python-basics"])
    assert ok is False
    assert errors
    assert not warnings


def test_unknown_kp_warns_not_rejects():
    ok, errors, warnings = validate_tags("information-engineering", "foundation", ["made-up-kp"])
    assert ok is True
    assert not errors
    assert warnings


def test_valid_tags_clean():
    ok, errors, warnings = validate_tags(
        "meteorology-geoscience", "foundation", ["atmosphere-basics", "weather-observation"]
    )
    assert ok is True
    assert not errors
    assert not warnings


def test_kp_from_any_level_of_discipline_accepted():
    ok, errors, warnings = validate_tags(
        "meteorology-geoscience", "foundation", ["radar-satellite-analysis"]
    )
    assert ok is True
    assert not errors
    assert not warnings
