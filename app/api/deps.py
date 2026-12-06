"""Shared FastAPI dependencies."""
from fastapi import Request
from sqlalchemy.orm import Session


def get_db(request: Request):
    with Session(request.app.state.engine) as db:
        yield db
