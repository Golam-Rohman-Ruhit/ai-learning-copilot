"""Student Q&A endpoint: tag-constrained RAG with citations and abstention."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db import crud
from app.llm.client import LLMError
from app.rag.generator import answer_question
from app.security import require_role

router = APIRouter(tags=["qa"])


@router.get("/qa/ask")
def ask(
    question: str,
    discipline: str,
    level: str | None = None,
    mode: str = "filtered",
    request: Request = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("student")),
):
    if not question.strip():
        raise HTTPException(status_code=400, detail="question is required")
    if mode not in ("baseline", "filtered"):
        mode = "filtered"
    profile = crud.get_profile(db, user["username"])
    effective_level = level or (profile.level if profile else "foundation")
    # Weak-point filtering only applies when the question matches the profile's
    # discipline — otherwise cross-discipline questions would wrongly abstain.
    effective_kps = (
        profile.weak_points if profile and profile.discipline == discipline else None
    )
    try:
        result = answer_question(
            request.app.state.store,
            request.app.state.llm,
            question,
            discipline,
            effective_level,
            kps=effective_kps,
            mode=mode,
            settings=request.app.state.settings,
        )
    except LLMError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"The assistant is not configured correctly: {exc}",
        )
    citations = [
        {
            "resource_id": c.resource_id,
            "title": c.title,
            "chunk_index": c.chunk_index,
            "text_excerpt": c.text_excerpt,
            "page": c.page,
        }
        for c in result.citations
    ]
    crud.add_qa_log(
        db, user["username"], question, result.text, citations,
        result.mode, result.latency_ms, result.abstained,
    )
    crud.add_activity_log(
        db, user["username"], "qa_ask",
        {"question": question[:200], "abstained": result.abstained},
    )
    db.commit()
    return {
        "text": result.text,
        "citations": citations,
        "abstained": result.abstained,
        "evidence_score": result.evidence_score,
        "mode": result.mode,
        "latency_ms": result.latency_ms,
    }
