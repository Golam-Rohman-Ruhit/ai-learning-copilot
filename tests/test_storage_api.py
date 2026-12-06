"""API tests for the storage budget breaker and meter."""
from fastapi.testclient import TestClient

from app.config import Settings
from tests.fakes import FakeEmbeddings


def _make_app(tmp_path, monkeypatch, budget_gb):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "app.db"))
    monkeypatch.setenv("CHROMA_PATH", str(tmp_path / "chroma"))
    monkeypatch.setenv("SECRET_KEY", "test")
    monkeypatch.setenv("TEACHER_ACCESS_CODE", "code")
    monkeypatch.setenv("STORAGE_BUDGET_GB", budget_gb)
    from app.main import create_app

    class FakeLLM:
        def __call__(self, messages):
            return "ok"

    return create_app(settings=Settings(_env_file=None), embedding_fn=FakeEmbeddings(), llm=FakeLLM())


def _teacher(app):
    client = TestClient(app)
    token = client.post(
        "/auth/login", json={"username": "Tchr", "access_code": "code"}
    ).json()["token"]
    return client, {"Authorization": f"Bearer {token}"}


def test_storage_meter_reports_usage(tmp_path, monkeypatch):
    app = _make_app(tmp_path, monkeypatch, "9.5")
    client, headers = _teacher(app)
    with client:
        meter = client.get("/kb/storage", headers=headers)
        assert meter.status_code == 200
        body = meter.json()
        assert body["budget_bytes"] == int(9.5 * 1024 ** 3)
        assert "GB" in body["message"]


def test_upload_blocked_when_budget_exceeded(tmp_path, monkeypatch):
    app = _make_app(tmp_path, monkeypatch, "0.000001")  # ~1 KB budget
    client, headers = _teacher(app)
    with client:
        response = client.post(
            "/resources/upload",
            headers=headers,
            files={"file": ("big.txt", b"x" * 100000, "text/plain")},
            data={"title": "Too Big", "knowledge_points": "atmosphere-basics",
                  "discipline": "meteorology-geoscience", "level": "foundation"},
        )
        assert response.status_code == 413
        assert "budget" in response.json()["detail"].lower()


def test_reminder_message_at_90_percent(tmp_path, monkeypatch):
    from app.storage_budget import storage_message

    message = storage_message(0.92 * 9.5 * 1024 ** 3)
    assert "REMINDER" in message
