"""Application settings. Precedence: environment variables > config.yaml > built-in defaults."""
from pathlib import Path

import yaml
from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent

BUILTIN_DEFAULTS = {
    "llm_provider": "qwen",
    "llm_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "llm_model": "qwen-plus",
    "embedding_device": "auto",
    "db_path": "data/app.db",
    "chroma_path": "chroma_db",
    "abstain_threshold": 0.30,
    "rec_weights": {"P": 0.4, "K": 0.4, "D": 0.2},
    "quiz_level_thresholds": {"advanced": 0.8, "intermediate": 0.5},
    "llm_api_key": "",
}


def _load_yaml_defaults() -> dict:
    """Load config.yaml into a plain dict; missing file yields an empty dict."""
    path = PROJECT_ROOT / "config.yaml"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


DEFAULT_VALUES = {**BUILTIN_DEFAULTS, **_load_yaml_defaults()}


class Settings(BaseSettings):
    """Runtime settings for the AI Learning Copilot."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: str = DEFAULT_VALUES["llm_provider"]
    llm_base_url: str = DEFAULT_VALUES["llm_base_url"]
    llm_model: str = DEFAULT_VALUES["llm_model"]
    embedding_device: str = DEFAULT_VALUES["embedding_device"]
    db_path: str = DEFAULT_VALUES["db_path"]
    chroma_path: str = DEFAULT_VALUES["chroma_path"]
    abstain_threshold: float = DEFAULT_VALUES["abstain_threshold"]
    rec_weights: dict = DEFAULT_VALUES["rec_weights"]
    quiz_level_thresholds: dict = DEFAULT_VALUES["quiz_level_thresholds"]
    llm_api_key: str = Field(
        default=DEFAULT_VALUES["llm_api_key"],
        validation_alias=AliasChoices("LLM_API_KEY", "DEEPSEEK_API_KEY", "DASHSCOPE_API_KEY"),
    )

    @property
    def has_llm_key(self) -> bool:
        return bool(self.llm_api_key.strip())
