"""FastAPI application factory.

Run with: uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import auth, kb_admin, logs, qa, quiz_profile
from app.config import Settings
from app.db.session import build_engine, init_db
from app.kb.vector_store import VectorStore
from app.ratelimit import SlidingWindowLimiter, make_rate_limit_middleware
from app.security import make_serializer


def create_app(
    settings: Settings | None = None,
    store: VectorStore | None = None,
    embedding_fn=None,
    llm=None,
) -> FastAPI:
    """Build the API app. Tests inject fakes via store/embedding_fn/llm."""
    settings = settings or Settings()
    engine = build_engine(settings)
    init_db(engine)
    if store is None:
        store = VectorStore(settings, embedding_fn=embedding_fn)
    if llm is None:
        from functools import partial

        from app.llm.client import generate_chat

        llm = partial(generate_chat, settings=settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(title="AI Learning Copilot", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.store = store
    app.state.llm = llm
    app.state.serializer = make_serializer(settings)

    limiter = SlidingWindowLimiter(max_requests=settings.rate_limit_per_minute)
    app.middleware("http")(make_rate_limit_middleware(limiter))

    app.include_router(auth.router)
    app.include_router(qa.router)
    app.include_router(kb_admin.router)
    app.include_router(quiz_profile.router)
    app.include_router(logs.router)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app
