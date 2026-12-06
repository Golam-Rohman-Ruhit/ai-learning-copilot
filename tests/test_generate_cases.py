"""Tests for the case-task bank generator."""
import json


def test_case_generator_meets_brief_target(tmp_path, monkeypatch):
    """Generator must produce enough cases to reach the brief's 60-case target."""
    cases_dir = tmp_path / "cases"
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr("scripts.generate_cases.CASES_DIR", cases_dir)
    monkeypatch.setattr("scripts.generate_cases.MANIFEST_PATH", manifest_path)

    from scripts.generate_cases import main

    main()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert len(manifest) >= 54  # plus the 6 hand-written cases -> >= 60 total
    for entry in manifest:
        assert entry["case"] is True
        assert entry["discipline"] in ("meteorology-geoscience", "information-engineering")
        assert entry["level"] in ("foundation", "intermediate", "advanced")
        assert entry["knowledge_points"]
        assert (cases_dir / f"{entry['file'].split('/')[-1]}").exists()


def test_case_generator_idempotent(tmp_path, monkeypatch):
    cases_dir = tmp_path / "cases"
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr("scripts.generate_cases.CASES_DIR", cases_dir)
    monkeypatch.setattr("scripts.generate_cases.MANIFEST_PATH", manifest_path)

    from scripts.generate_cases import main

    main()
    first = json.loads(manifest_path.read_text(encoding="utf-8"))
    main()
    second = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert len(first) == len(second)


def test_case_tags_valid_against_dictionary():
    import yaml

    from app.config import PROJECT_ROOT
    from scripts.generate_cases import CASES

    tag_dict = yaml.safe_load(
        (PROJECT_ROOT / "data" / "tag_dictionary.yaml").read_text(encoding="utf-8")
    )
    for case in CASES:
        _case_id, _title, discipline, level, kps, _scenario, _tasks = case
        assert level in tag_dict[discipline], f"bad level in {_case_id}"
        allowed = {kp for lvl in tag_dict[discipline].values() for kp in lvl}
        for kp in kps:
            assert kp in allowed, f"bad kp {kp} in {_case_id}"
