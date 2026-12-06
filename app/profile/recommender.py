"""Weighted recommender: S = 0.4P + 0.4K + 0.2D (weights configurable)."""
from dataclasses import dataclass

from app.config import Settings
from app.db.models import LearnerProfile, Resource

LEVEL_RANK = {"foundation": 0, "intermediate": 1, "advanced": 2}


@dataclass
class ScoredResource:
    resource: Resource
    score: float
    breakdown: dict  # {"P": discipline fit, "K": knowledge-gap fit, "D": difficulty fit}


def recommend(
    profile: LearnerProfile,
    resources: list[Resource],
    n: int = 5,
    weights: dict | None = None,
) -> list[ScoredResource]:
    """Rank approved resources by S = wP*P + wK*K + wD*D, all terms normalized to 0-1.

    P = discipline match (1.0/0.0), K = share of weak points covered,
    D = 1 - |level rank difference| / 2.
    """
    weights = weights if weights is not None else Settings().rec_weights
    w_p = weights.get("P", 0.4)
    w_k = weights.get("K", 0.4)
    w_d = weights.get("D", 0.2)
    scored: list[ScoredResource] = []
    for resource in resources:
        if resource.status != "approved":
            continue
        p = 1.0 if resource.discipline == profile.discipline else 0.0
        weak = set(profile.weak_points or [])
        if weak:
            k = len(set(resource.knowledge_points or []) & weak) / len(weak)
        else:
            k = 0.0
        d = 1 - abs(
            LEVEL_RANK.get(profile.level, 0) - LEVEL_RANK.get(resource.level, 0)
        ) / 2
        score = w_p * p + w_k * k + w_d * d
        scored.append(ScoredResource(resource=resource, score=score, breakdown={"P": p, "K": k, "D": d}))
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:n]


def update_profile_after_task(
    profile: LearnerProfile, completed_resource: Resource
) -> LearnerProfile:
    """Return a NEW profile with the completed resource's KPs removed from weak points."""
    covered = set(completed_resource.knowledge_points or [])
    weak_points = [kp for kp in (profile.weak_points or []) if kp not in covered]
    return LearnerProfile(
        username=profile.username,
        discipline=profile.discipline,
        level=profile.level,
        weak_points=weak_points,
        goals=list(profile.goals or []),
        quiz_score=profile.quiz_score,
    )
