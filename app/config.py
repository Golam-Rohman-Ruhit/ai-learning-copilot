"""Application settings. Precedence: environment variables > config.yaml > built-in defaults."""
from pathlib import Path

import yaml
from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Marker value meaning "no secret configured" — never used for actual signing.
DEV_DEFAULT_SECRET = "dev-secret-change-in-production"

BUILTIN_DEFAULTS = {
    "llm_provider": "deepseek",
    "llm_base_url": "https://api.deepseek.com/v1",
    "llm_model": "deepseek-chat",
    "llm_fallback_providers": ["nvidia", "gemini", "glm"],
    "embedding_device": "auto",
    "db_path": "data/app.db",
    "chroma_path": "chroma_db",
    "abstain_threshold": 0.40,
    "rec_weights": {"P": 0.4, "K": 0.4, "D": 0.2},
    "quiz_level_thresholds": {"advanced": 0.8, "intermediate": 0.5},
    "llm_api_key": "",
    "secret_key": DEV_DEFAULT_SECRET,
    "rate_limit_per_minute": 30,
    "teacher_access_code": "",
    "public_mode": False,
    "ollama_base_url": "http://127.0.0.1:11434/v1",
    "ollama_model": "qwen2.5:7b",
    "cloudflare_account_id": "",
    "cloudflare_model": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
    "corpus_dir": "",
    "storage_budget_gb": 9.5,
    "r2_account_id": "1831c1a12118546bac7d18205003cd2d",
    "r2_bucket": "copilot-corpus",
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
    llm_fallback_providers: list = DEFAULT_VALUES["llm_fallback_providers"]
    embedding_device: str = DEFAULT_VALUES["embedding_device"]
    db_path: str = DEFAULT_VALUES["db_path"]
    chroma_path: str = DEFAULT_VALUES["chroma_path"]
    abstain_threshold: float = DEFAULT_VALUES["abstain_threshold"]
    rec_weights: dict = DEFAULT_VALUES["rec_weights"]
    quiz_level_thresholds: dict = DEFAULT_VALUES["quiz_level_thresholds"]
    llm_api_key: str = Field(default="", validation_alias="LLM_API_KEY")
    qwen_api_key: str = Field(default="", validation_alias=AliasChoices("DASHSCOPE_API_KEY", "LLM_API_KEY"))
    deepseek_api_key: str = Field(default="", validation_alias="DEEPSEEK_API_KEY")
    glm_api_key: str = Field(default="", validation_alias="GLM_API_KEY")
    nvidia_api_key: str = Field(default="", validation_alias="NVIDIA_API_KEY")
    gemini_api_key: str = Field(default="", validation_alias="GEMINI_API_KEY")
    secret_key: str = Field(
        default=DEFAULT_VALUES["secret_key"], validation_alias="SECRET_KEY"
    )
    rate_limit_per_minute: int = Field(
        default=DEFAULT_VALUES["rate_limit_per_minute"], validation_alias="RATE_LIMIT_PER_MINUTE"
    )
    teacher_access_code: str = Field(
        default=DEFAULT_VALUES["teacher_access_code"], validation_alias="TEACHER_ACCESS_CODE"
    )
    public_mode: bool = Field(default=DEFAULT_VALUES["public_mode"], validation_alias="PUBLIC_MODE")
    ollama_base_url: str = Field(
        default=DEFAULT_VALUES["ollama_base_url"], validation_alias="OLLAMA_BASE_URL"
    )
    ollama_model: str = Field(default=DEFAULT_VALUES["ollama_model"], validation_alias="OLLAMA_MODEL")
    cloudflare_account_id: str = Field(
        default=DEFAULT_VALUES["cloudflare_account_id"], validation_alias="CLOUDFLARE_ACCOUNT_ID"
    )
    cloudflare_model: str = Field(
        default=DEFAULT_VALUES["cloudflare_model"], validation_alias="CLOUDFLARE_MODEL"
    )
    cloudflare_api_token: str = Field(
        default="", validation_alias="CLOUDFLARE_API_TOKEN"
    )
    corpus_dir: str = Field(default=DEFAULT_VALUES["corpus_dir"], validation_alias="CORPUS_DIR")
    storage_budget_gb: float = Field(
        default=DEFAULT_VALUES["storage_budget_gb"], validation_alias="STORAGE_BUDGET_GB"
    )
    r2_account_id: str = Field(
        default=DEFAULT_VALUES["r2_account_id"], validation_alias="R2_ACCOUNT_ID"
    )
    r2_bucket: str = Field(default=DEFAULT_VALUES["r2_bucket"], validation_alias="R2_BUCKET")
    r2_access_key_id: str = Field(default="", validation_alias="R2_ACCESS_KEY_ID")
    r2_secret_access_key: str = Field(default="", validation_alias="R2_SECRET_ACCESS_KEY")

    @property
    def has_llm_key(self) -> bool:
        keys = (self.llm_api_key, self.qwen_api_key, self.deepseek_api_key,
                self.glm_api_key, self.nvidia_api_key, self.gemini_api_key)
        return any(k.strip() for k in keys)
