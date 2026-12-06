"""Tests for token signing and secret-key resolution."""
from app.security import resolve_secret


def test_env_secret_wins(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "env-secret-value")
    from app.config import Settings

    assert resolve_secret(Settings()) == "env-secret-value"


def test_default_secret_is_not_used(tmp_path, monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "app.db"))
    from app.config import Settings

    secret1 = resolve_secret(Settings())
    assert secret1 != "dev-secret-change-in-production"
    assert (tmp_path / "secret.key").exists()


def test_generated_secret_persists(tmp_path, monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "app.db"))
    from app.config import Settings

    secret1 = resolve_secret(Settings())
    secret2 = resolve_secret(Settings())
    assert secret1 == secret2
    assert len(secret1) == 64  # token_hex(32)
