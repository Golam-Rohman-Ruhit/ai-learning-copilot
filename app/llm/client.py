"""Provider-abstracted OpenAI-compatible chat client with fallback chain."""
from dataclasses import dataclass
from time import sleep

import httpx

from app.config import Settings

RETRIABLE_STATUS = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 3
MAX_TOKENS_CAP = 8192

PRESETS: dict[str, tuple[str, str]] = {
    "qwen": ("https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen-plus"),
    "deepseek": ("https://api.deepseek.com/v1", "deepseek-chat"),
    "glm": ("https://open.bigmodel.cn/api/paas/v4", "glm-4-flash"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "nvidia/nemotron-3.5-lightning-30b-a3b"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.5-flash"),
    "ollama": ("http://127.0.0.1:11434/v1", "qwen2.5:7b"),
    "cloudflare": ("https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1",
                   "@cf/meta/llama-3.3-70b-instruct-fp8-fast"),
}

# Public mode never routes to paid providers — strangers must not burn the
# owner's API budget. Everything else has a free tier or is local.
PAID_PROVIDERS = {"deepseek", "generic"}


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
        "ollama": "ollama",  # local server — any non-empty key satisfies OpenAI-compat
        "cloudflare": settings.cloudflare_api_token,
    }
    table = {}
    for name, (base_url, model) in PRESETS.items():
        if name == "ollama":
            base_url, model = settings.ollama_base_url, settings.ollama_model
        if name == "cloudflare":
            base_url = base_url.format(account=settings.cloudflare_account_id)
            model = settings.cloudflare_model
        key = keys.get(name, "") or settings.llm_api_key
        table[name] = Provider(name=name, base_url=base_url, model=model, api_key=key)
    return table


def generate_chat(
    messages: list[dict],
    settings: Settings | None = None,
    temperature: float = 0.2,
    max_tokens: int = 2048,
    timeout_s: float = 60.0,
    client: httpx.Client | None = None,
    direct_client: httpx.Client | None = None,
) -> str:
    """Generate a chat completion, trying primary provider then fallbacks.

    Each request is attempted over the proxied client first, then over the
    direct client — mixed networks (system proxy + direct reachability)
    succeed either way. When no clients are injected, both are built here.
    """
    settings = settings or Settings()
    table = provider_table(settings)
    order = [settings.llm_provider] + [
        p for p in settings.llm_fallback_providers if p != settings.llm_provider
    ]
    if settings.public_mode:
        order = [p for p in order if p not in PAID_PROVIDERS]
    errors: list[str] = []
    own_clients = client is None
    if own_clients:
        clients = [httpx.Client(timeout=timeout_s), httpx.Client(timeout=timeout_s, trust_env=False)]
    else:
        clients = [client]
        if direct_client is not None:
            clients.append(direct_client)
    try:
        for name in order:
            provider = table.get(name)
            if provider is None or not provider.api_key:
                continue
            try:
                return _call_provider(clients, provider, messages, temperature, max_tokens, timeout_s)
            except LLMError as exc:
                errors.append(f"{name}: {exc}")
        if errors:
            raise LLMError("No LLM provider succeeded: " + "; ".join(errors))
        raise LLMError("No LLM API key configured for any provider")
    finally:
        if own_clients:
            for built in clients:
                built.close()


def _call_provider(
    clients: list[httpx.Client],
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
    effective_max_tokens = max_tokens
    for attempt in range(MAX_ATTEMPTS):
        for client in clients:
            payload["max_tokens"] = effective_max_tokens
            try:
                response = client.post(url, json=payload, headers=headers)
            except (httpx.TimeoutException, httpx.HTTPError) as exc:
                last_error = LLMError(f"network error ({type(exc).__name__})")
                continue  # try the other transport, then the next attempt
            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"].get("content")
                if content:
                    return content
                # Reasoning models can exhaust max_tokens on reasoning and
                # return null content — escalate and retry.
                if effective_max_tokens < MAX_TOKENS_CAP:
                    effective_max_tokens = min(effective_max_tokens * 2, MAX_TOKENS_CAP)
                    last_error = LLMError(f"empty content at max_tokens={effective_max_tokens // 2}")
                    continue
                raise LLMError(
                    f"provider {provider.name} returned empty content at max_tokens cap"
                )
            if response.status_code in RETRIABLE_STATUS:
                last_error = LLMError(f"status {response.status_code}")
                continue
            raise LLMError(
                f"provider {provider.name} returned status {response.status_code}: "
                f"{response.text[:200]}"
            )
        sleep(0.5 * (attempt + 1))
    raise last_error or LLMError(f"provider {provider.name} failed after {MAX_ATTEMPTS} attempts")
