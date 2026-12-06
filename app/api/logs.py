"""Teacher endpoint: recent Q&A and activity logs."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db.models import ActivityLog, QALog
from app.security import require_role

router = APIRouter(tags=["logs"])


@router.get("/logs")
def logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("teacher")),
):
    qa_rows = db.execute(
        select(QALog).order_by(QALog.created_at.desc(), QALog.id.desc()).limit(limit)
    ).scalars().all()
    activity_rows = db.execute(
        select(ActivityLog).order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc()).limit(limit)
    ).scalars().all()
    return {
        "qa_logs": [
            {
                "id": q.id,
                "username": q.username,
                "question": q.question[:200],
                "abstained": q.abstained,
                "mode": q.mode,
                "latency_ms": q.latency_ms,
                "created_at": str(q.created_at),
            }
            for q in qa_rows
        ],
        "activity_logs": [
            {
                "id": a.id,
                "username": a.username,
                "action": a.action,
                "detail": a.detail,
                "created_at": str(a.created_at),
            }
            for a in activity_rows
        ],
    }
