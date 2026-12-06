"""Tests for public-exposure hardening: rate limiting and teacher access code."""
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from tests.fakes import FakeEmbeddings


def _make_app(tmp_path, monkeypatch, extra_env):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "app.db"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    for key, value in extra_env.items():
        monkeypatch.setenv(key, value)
    from app.main import create_app

    class FakeLLM:
        def __call__(self, messages):
            return "ok"

    return create_app(settings=Settings(_env_file=None), embedding_fn=FakeEmbeddings(), llm=FakeLLM())


def test_login_rate_limited(tmp_path, monkeypatch):
    app = _make_app(tmp_path, monkeypatch, {"RATE_LIMIT_PER_MINUTE": "3"})
    with TestClient(app) as client:
        for i in range(3):
            response = client.post("/auth/login", json={"username": f"user{i}"})
            assert response.status_code == 200
        blocked = client.post("/auth/login", json={"username": "user4"})
        assert blocked.status_code == 429


def test_qa_rate_limited(tmp_path, monkeypatch):
    # Budget of 3 per minute is shared with the login call (1 hit), so 2 asks pass.
    app = _make_app(tmp_path, monkeypatch, {"RATE_LIMIT_PER_MINUTE": "3"})
    with TestClient(app) as client:
        token = client.post("/auth/login", json={"username": "stu"}).json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        for _ in range(2):
            response = client.get(
                "/qa/ask", params={"question": "q", "discipline": "meteorology-geoscience"},
                headers=headers,
            )
            assert response.status_code == 200
        blocked = client.get(
            "/qa/ask", params={"question": "q", "discipline": "meteorology-geoscience"},
            headers=headers,
        )
        assert blocked.status_code == 429


def test_teacher_code_required_when_configured(tmp_path, monkeypatch):
    """Any username + the correct password => teacher; without it => student."""
    app = _make_app(tmp_path, monkeypatch, {"TEACHER_ACCESS_CODE": "secret-code"})
    with TestClient(app) as client:
        no_code = client.post("/auth/login", json={"username": "Anyone"})
        assert no_code.status_code == 200
        assert no_code.json()["role"] == "student"
        bad_code = client.post(
            "/auth/login", json={"username": "Anyone", "access_code": "wrong"}
        )
        assert bad_code.status_code == 200
        assert bad_code.json()["role"] == "student"
        good = client.post(
            "/auth/login", json={"username": "Anyone", "access_code": "secret-code"}
        )
        assert good.status_code == 200
        assert good.json()["role"] == "teacher"


def test_teacher_code_disabled_by_default(tmp_path, monkeypatch):
    app = _make_app(tmp_path, monkeypatch, {})
    with TestClient(app) as client:
        response = client.post("/auth/login", json={"username": "teacher_ann"})
        assert response.status_code == 200
        assert response.json()["role"] == "student"  # no code configured => no teacher role


def test_student_login_never_needs_code(tmp_path, monkeypatch):
    app = _make_app(tmp_path, monkeypatch, {"TEACHER_ACCESS_CODE": "secret-code"})
    with TestClient(app) as client:
        response = client.post("/auth/login", json={"username": "student1"})
        assert response.status_code == 200
        assert response.json()["role"] == "student"
