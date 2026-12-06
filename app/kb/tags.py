"""Tag dictionary and metadata validation for course resources."""
from pathlib import Path

import yaml

from app.config import PROJECT_ROOT

TAG_DICT_PATH = PROJECT_ROOT / "data" / "tag_dictionary.yaml"


def load_tag_dict(path: Path = TAG_DICT_PATH) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


TAG_DICT = load_tag_dict()


def validate_tags(
    discipline: str, level: str, knowledge_points: list[str]
) -> tuple[bool, list[str], list[str]]:
    """Validate (discipline, level, knowledge_points) against the tag dictionary.

    Returns (ok, errors, warnings): unknown discipline/level are errors;
    unknown knowledge points are warnings only.
    """
    errors: list[str] = []
    warnings: list[str] = []
    levels = TAG_DICT.get(discipline)
    if levels is None:
        errors.append(f"Unknown discipline '{discipline}'. Allowed: {sorted(TAG_DICT)}")
        return False, errors, warnings
    if level not in levels:
        errors.append(
            f"Unknown level '{level}' for discipline '{discipline}'. Allowed: {sorted(levels)}"
        )
        return False, errors, warnings
    allowed_kps = {kp for level_kps in levels.values() for kp in level_kps}
    for kp in knowledge_points:
        if kp not in allowed_kps:
            warnings.append(f"Unknown knowledge point '{kp}' for discipline '{discipline}'")
    return True, errors, warnings
