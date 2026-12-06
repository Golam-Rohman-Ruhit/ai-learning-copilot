"""Tests for app.config: settings loading from defaults, yaml, and env."""
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def clean_env(monkeypatch):
    """Remove all settings-related env vars so defaults/yaml drive the test."""
    for key in (
        "LLM_PROVIDER", "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL",
        "EMBEDDING_DEVICE", "DB_PATH", "CHROMA_PATH", "ABSTAIN_THRESHOLD",
        "DEEPSEEK_API_KEY", "DASHSCOPE_API_KEY", "GLM_API_KEY",
        "NVIDIA_API_KEY", "GEMINI_API_KEY", "SECRET_KEY",
    ):
        monkeypatch.delenv(key, raising=False)
    return monkeypatch


def test_settings_defaults(clean_env):
    from app.config import Settings
    s = Settings(_env_file=None)
    assert s.llm_provider == "qwen"
    assert s.llm_base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert s.llm_model == "qwen-plus"
    assert s.llm_fallback_providers == ["glm", "nvidia", "gemini"]
    assert s.embedding_device == "auto"
    assert s.abstain_threshold == pytest.approx(0.30)
    assert s.rec_weights == {"P": 0.4, "K": 0.4, "D": 0.2}
    assert s.quiz_level_thresholds == {"advanced": 0.8, "intermediate": 0.5}


def test_env_overrides_yaml(clean_env):
    monkeypatch = clean_env
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("ABSTAIN_THRESHOLD", "0.25")
    from app.config import Settings
    s = Settings(_env_file=None)
    assert s.llm_provider == "deepseek"
    assert s.abstain_threshold == pytest.approx(0.25)


def test_deepseek_key_env_alias(clean_env):
    clean_env.setenv("DEEPSEEK_API_KEY", "sk-test-123")
    from app.config import Settings
    s = Settings(_env_file=None)
    assert s.deepseek_api_key == "sk-test-123"


def test_dashscope_key_env_alias(clean_env):
    clean_env.setenv("DASHSCOPE_API_KEY", "sk-qwen-456")
    from app.config import Settings
    s = Settings(_env_file=None)
    assert s.qwen_api_key == "sk-qwen-456"


def test_glm_nvidia_gemini_keys(clean_env):
    clean_env.setenv("GLM_API_KEY", "glm-key")
    clean_env.setenv("NVIDIA_API_KEY", "nv-key")
    clean_env.setenv("GEMINI_API_KEY", "gem-key")
    from app.config import Settings
    s = Settings(_env_file=None)
    assert s.glm_api_key == "glm-key"
    assert s.nvidia_api_key == "nv-key"
    assert s.gemini_api_key == "gem-key"


def test_missing_key_ok_at_import(clean_env):
    from app.config import Settings
    s = Settings(_env_file=None)
    assert s.qwen_api_key == ""
    assert s.has_llm_key is False


def test_gitignore_has_env():
    lines = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    stripped = {line.strip() for line in lines}
    assert ".env" in stripped
    assert ".env.example" not in stripped


def test_logging_setup_configures_root():
    import logging
    from app.logging_config import setup_logging
    setup_logging()
    assert logging.getLogger().level == logging.INFO
    assert any(getattr(h, "stream", None) is not None for h in logging.getLogger().handlers)
