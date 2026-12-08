"""Student endpoints: diagnostic quiz, profile, recommendations, task tracking."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db import crud
from app.db.models import Resource, TaskRecord
from app.profile.quiz import build_profile, get_quiz_questions, score_quiz
from app.profile.recommender import recommend, update_profile_after_task
from app.security import require_role

router = APIRouter(tags=["quiz-profile"])


@router.get("/quiz/questions")
def questions(discipline: str, user: dict = Depends(require_role("student"))):
    return get_quiz_questions(discipline)


class QuizSubmitRequest(BaseModel):
    discipline: str
    goals: list[str] = []
    answers: list[dict] = []


@router.post("/quiz/submit")
def submit(
    body: QuizSubmitRequest,
    request: Request = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("student")),
):
    result = score_quiz(body.discipline, body.answers)
    profile = build_profile(
        user["username"], body.discipline, body.goals, result, request.app.state.settings
    )
    crud.upsert_profile(
        db, user["username"],
        discipline=profile.discipline, level=profile.level,
        weak_points=profile.weak_points, goals=profile.goals, quiz_score=profile.quiz_score,
    )
    crud.add_activity_log(db, user["username"], "quiz_submit", {"score": result.score})
    db.commit()
    return {
        "score": result.score,
        "level": profile.level,
        "weak_points": profile.weak_points,
        "discipline": profile.discipline,
    }


@router.get("/profile")
def profile(db: Session = Depends(get_db), user: dict = Depends(require_role("student"))):
    p = crud.get_profile(db, user["username"])
    if p is None:
        raise HTTPException(status_code=404, detail="No profile yet — take the diagnostic quiz first")
    return {
        "username": p.username,
        "discipline": p.discipline,
        "level": p.level,
        "weak_points": p.weak_points,
        "goals": p.goals,
        "quiz_score": p.quiz_score,
    }


@router.get("/recommendations")
def recommendations(
    request: Request = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("student")),
):
    p = crud.get_profile(db, user["username"])
    if p is None:
        raise HTTPException(status_code=404, detail="Take the diagnostic quiz first")
    scored = recommend(p, crud.list_resources(db), n=5)
    return [
        {
            "resource_id": s.resource.id,
            "title": s.resource.title,
            "discipline": s.resource.discipline,
            "level": s.resource.level,
            "knowledge_points": s.resource.knowledge_points,
            "resource_type": s.resource.resource_type,
            "score": round(s.score, 4),
            "breakdown": {k: round(v, 4) for k, v in s.breakdown.items()},
        }
        for s in scored
    ]


@router.get("/tasks")
def my_tasks(db: Session = Depends(get_db), user: dict = Depends(require_role("student"))):
    rows = db.execute(
        select(TaskRecord)
        .where(TaskRecord.username == user["username"])
        .order_by(TaskRecord.completed_at.desc(), TaskRecord.id.desc())
    ).scalars().all()
    tasks = []
    for record in rows:
        resource = db.get(Resource, record.resource_id)
        tasks.append({
            "resource_id": record.resource_id,
            "kind": record.kind,
            "title": resource.title if resource else "(deleted)",
            "completed_at": str(record.completed_at),
        })
    return tasks


class TaskCompleteRequest(BaseModel):
    resource_id: int
    kind: str = "resource"


@router.post("/tasks/complete")
def complete_task(
    body: TaskCompleteRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("student")),
):
    resource = db.get(Resource, body.resource_id)
    if resource is None or resource.status != "approved":
        raise HTTPException(status_code=404, detail="Approved resource not found")
    recorded = crud.add_task_record(db, user["username"], body.resource_id, kind=body.kind)
    if recorded:
        p = crud.get_profile(db, user["username"])
        if p is not None:
            # Cautious mastery rule: a weak point clears only after TWO completed
            # resources cover it — one completion is practice, not mastery.
            MASTERY_THRESHOLD = 2
            completed = db.execute(
                select(TaskRecord).where(TaskRecord.username == user["username"])
            ).scalars().all()
            cover_counts: dict[str, int] = {}
            for record in completed:
                done_resource = db.get(Resource, record.resource_id)
                if done_resource is None:
                    continue
                for kp in done_resource.knowledge_points or []:
                    cover_counts[kp] = cover_counts.get(kp, 0) + 1
            weak_points = [
                kp for kp in (p.weak_points or [])
                if cover_counts.get(kp, 0) < MASTERY_THRESHOLD
            ]
            crud.upsert_profile(
                db, user["username"],
                discipline=p.discipline, level=p.level,
                weak_points=weak_points, goals=p.goals,
                quiz_score=p.quiz_score,
            )
        crud.add_activity_log(
            db, user["username"], "task_complete", {"resource_id": body.resource_id}
        )
    db.commit()
    return {"recorded": recorded}
