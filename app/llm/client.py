"""Provider-abstracted OpenAI-compatible chat client with fallback chain."""
from dataclasses import dataclass
from time import sleep

import httpx

from app.config import Settings

RETRIABLE_STATUS = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 3

PRESETS: dict[str, tuple[str, str]] = {
    "qwen": ("https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen-plus"),
    "deepseek": ("https://api.deepseek.com/v1", "deepseek-chat"),
    "glm": ("https://open.bigmodel.cn/api/paas/v4", "glm-4-flash"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "meta/llama-3.3-70b-instruct"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.0-flash"),
}


class LLMError(Exception):
    """Raised when no LLM provider can serve the request."""


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    model: str
    api_key: str


def provider_table(settings: Settings) -> dict[str, Provider]:
    """All known providers with their configured API keys."""
    keys = {
        "qwen": settings.qwen_api_key,
        "deepseek": settings.deepseek_api_key,
        "glm": settings.glm_api_key,
        "nvidia": settings.nvidia_api_key,
        "gemini": settings.gemini_api_key,
    }
    table = {}
    for name, (base_url, model) in PRESETS.items():
        key = keys.get(name, "") or settings.llm_api_key
        table[name] = Provider(name=name, base_url=base_url, model=model, api_key=key)
    return table


def generate_chat(
    messages: list[dict],
    settings: Settings | None = None,
    temperature: float = 0.2,
    max_tokens: int = 1024,
    timeout_s: float = 60.0,
    client: httpx.Client | None = None,
) -> str:
    """Generate a chat completion, trying primary provider then fallbacks."""
    settings = settings or Settings()
    table = provider_table(settings)
    order = [settings.llm_provider] + [
        p for p in settings.llm_fallback_providers if p != settings.llm_provider
    ]
    errors: list[str] = []
    own_client = client is None
    if own_client:
        client = httpx.Client(timeout=timeout_s)
    try:
        for name in order:
            provider = table.get(name)
            if provider is None or not provider.api_key:
                continue
            try:
                return _call_provider(client, provider, messages, temperature, max_tokens, timeout_s)
            except LLMError as exc:
                errors.append(f"{name}: {exc}")
        if errors:
            raise LLMError("No LLM provider succeeded: " + "; ".join(errors))
        raise LLMError("No LLM API key configured for any provider")
    finally:
        if own_client:
            client.close()


def _call_provider(
    client: httpx.Client,
    provider: Provider,
    messages: list[dict],
    temperature: float,
    max_tokens: int,
    timeout_s: float,
) -> str:
    url = provider.base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": provider.model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {provider.api_key}",
        "Content-Type": "application/json",
    }
    last_error: LLMError | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            last_error = LLMError(f"timeout after {timeout_s}s")
            sleep(0.5 * (attempt + 1))
            continue
        except httpx.HTTPError as exc:
            raise LLMError(f"provider {provider.name} request failed: {exc}") from exc
        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        if response.status_code in RETRIABLE_STATUS:
            last_error = LLMError(f"status {response.status_code}")
            sleep(0.5 * (attempt + 1))
            continue
        raise LLMError(
            f"provider {provider.name} returned status {response.status_code}: "
            f"{response.text[:200]}"
        )
    raise last_error or LLMError(f"provider {provider.name} failed after {MAX_ATTEMPTS} attempts")
