"""Authentication: anonymous login issuing signed tokens."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.db import crud
from app.security import issue_token

router = APIRouter(tags=["auth"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    access_code: str = ""


@router.post("/auth/login")
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    username = body.username.strip()
    role = "teacher" if username.startswith("teacher_") else "student"
    configured_code = request.app.state.settings.teacher_access_code
    if role == "teacher" and configured_code and body.access_code != configured_code:
        raise HTTPException(
            status_code=403, detail="A valid teacher access code is required"
        )
    crud.get_or_create_user(db, username, role=role)
    crud.add_activity_log(db, username, "login")
    db.commit()
    token = issue_token(request.app.state.serializer, username, role)
    return {"token": token, "username": username, "role": role}
