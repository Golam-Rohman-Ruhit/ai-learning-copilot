"""Diagnostic quiz and rule-based learner profile."""
from dataclasses import dataclass
from pathlib import Path

import yaml

from app.config import PROJECT_ROOT, Settings
from app.db.models import LearnerProfile

QUIZ_PATH = PROJECT_ROOT / "data" / "quiz_questions.yaml"
WEAK_KP_THRESHOLD = 0.6


@dataclass
class QuizResult:
    score: float
    per_kp_correct: dict[str, int]
    per_kp_total: dict[str, int]


def _load_full_questions() -> list[dict]:
    with QUIZ_PATH.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or []


def get_quiz_questions(discipline: str) -> list[dict]:
    """Questions for a discipline, WITHOUT correct answers (safe to send to students)."""
    return [
        {
            "id": q["id"],
            "text": q["text"],
            "options": q["options"],
            "knowledge_point": q["knowledge_point"],
            "level": q["level"],
            "order": q["order"],
        }
        for q in _load_full_questions()
        if q["discipline"] == discipline
    ]


def score_quiz(discipline: str, answers: list[dict]) -> QuizResult:
    """Score answers against the quiz bank. Unanswered questions count as wrong."""
    questions = [q for q in _load_full_questions() if q["discipline"] == discipline]
    by_id = {q["id"]: q for q in questions}
    per_kp_correct: dict[str, int] = {}
    per_kp_total: dict[str, int] = {}
    n_correct = 0
    for q in questions:
        kp = q["knowledge_point"]
        per_kp_total[kp] = per_kp_total.get(kp, 0) + 1
    seen: set[int] = set()
    for answer in answers:
        qid = answer.get("question_id")
        q = by_id.get(qid)
        if q is None or qid in seen:
            continue
        seen.add(qid)
        if answer.get("selected_index") == q["correct_index"]:
            n_correct += 1
            kp = q["knowledge_point"]
            per_kp_correct[kp] = per_kp_correct.get(kp, 0) + 1
    total = len(questions)
    score = n_correct / total if total else 0.0
    return QuizResult(score=score, per_kp_correct=per_kp_correct, per_kp_total=per_kp_total)


def build_profile(
    username: str,
    discipline: str,
    goals: list[str],
    quiz_result: QuizResult,
    settings: Settings | None = None,
) -> LearnerProfile:
    """Rule-based profile: level from score thresholds, weak points from KP ratios."""
    settings = settings or Settings()
    thresholds = settings.quiz_level_thresholds
    if quiz_result.score >= thresholds["advanced"]:
        level = "advanced"
    elif quiz_result.score >= thresholds["intermediate"]:
        level = "intermediate"
    else:
        level = "foundation"
    if not quiz_result.per_kp_total:
        weak_points: list[str] = []
    else:
        ratios = {
            kp: quiz_result.per_kp_correct.get(kp, 0) / total
            for kp, total in quiz_result.per_kp_total.items()
        }
        weak_points = sorted(kp for kp, ratio in ratios.items() if ratio < WEAK_KP_THRESHOLD)
        if not weak_points and quiz_result.score < 1.0:
            weak_points = [min(ratios, key=ratios.get)]
    return LearnerProfile(
        username=username,
        discipline=discipline,
        level=level,
        weak_points=weak_points,
        goals=list(goals),
        quiz_score=quiz_result.score if quiz_result.per_kp_total else None,
    )
