"""CRUD helpers over SQLAlchemy sessions."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    ActivityLog,
    LearnerProfile,
    QALog,
    Resource,
    TaskRecord,
    User,
)


def create_user(db: Session, username: str, role: str = "student") -> User:
    user = User(username=username, role=role)
    db.add(user)
    return user


def get_or_create_user(db: Session, username: str, role: str = "student") -> User:
    user = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if user is None:
        user = create_user(db, username, role=role)
        db.flush()
    return user


def upsert_profile(
    db: Session,
    username: str,
    *,
    discipline: str,
    level: str,
    weak_points: list[str],
    goals: list[str],
    quiz_score: float | None,
) -> LearnerProfile:
    """Insert or update the single profile row for a username."""
    profile = db.execute(
        select(LearnerProfile).where(LearnerProfile.username == username)
    ).scalar_one_or_none()
    if profile is None:
        profile = LearnerProfile(username=username)
        db.add(profile)
    profile.discipline = discipline
    profile.level = level
    profile.weak_points = list(weak_points)
    profile.goals = list(goals)
    profile.quiz_score = quiz_score
    return profile


def get_profile(db: Session, username: str) -> LearnerProfile | None:
    return db.execute(
        select(LearnerProfile).where(LearnerProfile.username == username)
    ).scalar_one_or_none()


def add_task_record(db: Session, username: str, resource_id: int, kind: str = "resource") -> bool:
    """Idempotently record task completion. Returns True if a new record was inserted."""
    exists = db.execute(
        select(TaskRecord).where(
            TaskRecord.username == username,
            TaskRecord.resource_id == resource_id,
            TaskRecord.kind == kind,
        )
    ).scalar_one_or_none()
    if exists is not None:
        return False
    db.add(TaskRecord(username=username, resource_id=resource_id, kind=kind))
    return True


def list_resources(db: Session, status: str | None = None, discipline: str | None = None) -> list[Resource]:
    stmt = select(Resource)
    if status is not None:
        stmt = stmt.where(Resource.status == status)
    if discipline is not None:
        stmt = stmt.where(Resource.discipline == discipline)
    return list(db.execute(stmt).scalars().all())


def set_resource_status(db: Session, resource_id: int, status: str, note: str | None = None) -> Resource:
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise ValueError(f"Resource {resource_id} does not exist")
    resource.status = status
    if note is not None:
        resource.review_note = note
    from datetime import datetime, timezone

    resource.reviewed_at = datetime.now(timezone.utc)
    return resource


def add_qa_log(
    db: Session,
    username: str,
    question: str,
    answer: str,
    citations: list[dict],
    mode: str,
    latency_ms: float | None,
    abstained: bool,
) -> QALog:
    entry = QALog(
        username=username,
        question=question,
        answer=answer,
        citations=list(citations),
        mode=mode,
        latency_ms=latency_ms,
        abstained=abstained,
    )
    db.add(entry)
    return entry


def add_activity_log(db: Session, username: str, action: str, detail: dict | None = None) -> ActivityLog:
    entry = ActivityLog(username=username, action=action, detail=detail)
    db.add(entry)
    return entry
