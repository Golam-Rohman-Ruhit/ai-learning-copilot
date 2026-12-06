"""Tests for the provider-abstracted LLM client with fallback and retries."""
import json

import httpx
import pytest

from app.llm.client import LLMError, generate_chat, provider_table
from app.llm.prompts import ABSTAIN_MESSAGE, build_qa_prompt


@pytest.fixture
def clean_env(monkeypatch):
    for key in (
        "LLM_PROVIDER", "LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY",
        "DASHSCOPE_API_KEY", "DEEPSEEK_API_KEY", "GLM_API_KEY",
        "NVIDIA_API_KEY", "GEMINI_API_KEY",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr("app.llm.client.sleep", lambda s: None)
    from app.config import Settings

    return Settings(_env_file=None)


def make_client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


USER_MSG = [{"role": "user", "content": "hi"}]


def test_default_provider_is_deepseek(clean_env):
    table = provider_table(clean_env)
    assert table["deepseek"].base_url == "https://api.deepseek.com/v1"
    assert table["deepseek"].model == "deepseek-chat"
    assert table["qwen"].base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"


def test_provider_table_covers_all_presets(clean_env):
    table = provider_table(clean_env)
    assert set(table) == {"qwen", "deepseek", "glm", "nvidia", "gemini", "ollama", "cloudflare"}
    assert table["deepseek"].base_url == "https://api.deepseek.com/v1"
    assert table["glm"].model == "glm-4-flash"


def test_generate_chat_success(clean_env, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-ds")
    from app.config import Settings

    settings = Settings(_env_file=None)

    def handler(request):
        assert request.url.path.endswith("/chat/completions")
        assert request.headers["Authorization"] == "Bearer sk-ds"
        return httpx.Response(200, json={"choices": [{"message": {"content": "hello"}}]})

    result = generate_chat(USER_MSG, settings=settings, client=make_client(handler))
    assert result == "hello"


def test_retries_on_429(clean_env, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-ds")
    from app.config import Settings

    settings = Settings(_env_file=None)
    attempts = {"n": 0}

    def handler(request):
        attempts["n"] += 1
        if attempts["n"] < 3:
            return httpx.Response(429, json={})
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    assert generate_chat(USER_MSG, settings=settings, client=make_client(handler)) == "ok"
    assert attempts["n"] == 3


def test_llm_error_on_401(clean_env, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "bad-key")
    from app.config import Settings

    settings = Settings(_env_file=None)

    def handler(request):
        return httpx.Response(401, json={"error": "invalid key"})

    with pytest.raises(LLMError):
        generate_chat(USER_MSG, settings=settings, client=make_client(handler))


def test_fallback_to_nvidia_when_deepseek_down(clean_env, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-ds")
    monkeypatch.setenv("NVIDIA_API_KEY", "sk-nv")
    monkeypatch.setenv("GEMINI_API_KEY", "sk-gem")
    from app.config import Settings

    settings = Settings(_env_file=None)
    hosts = []

    def handler(request):
        hosts.append(request.url.host)
        if "deepseek" in str(request.url):
            return httpx.Response(500, json={})
        return httpx.Response(200, json={"choices": [{"message": {"content": "from fallback"}}]})

    result = generate_chat(USER_MSG, settings=settings, client=make_client(handler))
    assert result == "from fallback"
    assert any("integrate.api.nvidia" in host for host in hosts)


def test_provider_without_key_is_skipped(clean_env, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-ds")
    monkeypatch.setenv("GEMINI_API_KEY", "sk-gem")
    from app.config import Settings

    settings = Settings(_env_file=None)
    hosts = []

    def handler(request):
        hosts.append(request.url.host)
        if "deepseek" in str(request.url):
            return httpx.Response(500, json={})
        return httpx.Response(200, json={"choices": [{"message": {"content": "via gemini"}}]})

    result = generate_chat(USER_MSG, settings=settings, client=make_client(handler))
    assert result == "via gemini"
    assert not any("integrate.api.nvidia" in host for host in hosts)


def test_no_keys_raises_llm_error(clean_env):
    with pytest.raises(LLMError):
        generate_chat(USER_MSG, settings=clean_env, client=make_client(
            lambda r: httpx.Response(200, json={})))


def test_transport_error_falls_back_to_direct_client(clean_env, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-ds")
    from app.config import Settings

    settings = Settings()

    def proxy_handler(request):
        raise httpx.ConnectError("SSL EOF")

    def direct_handler(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": "direct ok"}}]})

    proxied = httpx.Client(transport=httpx.MockTransport(proxy_handler))
    direct = httpx.Client(transport=httpx.MockTransport(direct_handler))
    result = generate_chat(USER_MSG, settings=settings, client=proxied, direct_client=direct)
    assert result == "direct ok"


def test_empty_content_retries_with_higher_max_tokens(clean_env, monkeypatch):
    """Reasoning models can exhaust max_tokens on reasoning and return null content."""
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-ds")
    from app.config import Settings

    settings = Settings()
    seen = []

    def handler(request):
        payload = json.loads(request.read())
        seen.append(payload["max_tokens"])
        if payload["max_tokens"] <= 2048:
            return httpx.Response(200, json={"choices": [{"message": {"content": None}}]})
        return httpx.Response(200, json={"choices": [{"message": {"content": "answer"}}]})

    result = generate_chat(USER_MSG, settings=settings, client=make_client(handler))
    assert result == "answer"
    assert seen == [2048, 4096]


def test_public_mode_excludes_paid_providers(clean_env, monkeypatch):
    """Public usage must never burn the user's paid DeepSeek key."""
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-paid")
    monkeypatch.setenv("GEMINI_API_KEY", "sk-gem")
    monkeypatch.setenv("PUBLIC_MODE", "true")
    from app.config import Settings

    settings = Settings(_env_file=None)
    hosts = []

    def handler(request):
        hosts.append(request.url.host)
        return httpx.Response(200, json={"choices": [{"message": {"content": "free answer"}}]})

    result = generate_chat(USER_MSG, settings=settings, client=make_client(handler))
    assert result == "free answer"
    assert not any("deepseek" in host for host in hosts)
    assert any("generativelanguage" in host for host in hosts)


def test_public_mode_without_free_provider_raises(clean_env, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-paid")
    monkeypatch.setenv("PUBLIC_MODE", "true")
    from app.config import Settings

    settings = Settings(_env_file=None)
    with pytest.raises(LLMError):
        generate_chat(USER_MSG, settings=settings, client=make_client(
            lambda r: httpx.Response(200, json={"choices": [{"message": {"content": "x"}}]})))


def test_ollama_and_cloudflare_presets(clean_env):
    table = provider_table(clean_env)
    assert table["ollama"].base_url == "http://127.0.0.1:11434/v1"
    assert table["cloudflare"].base_url.startswith("https://api.cloudflare.com/client/v4/accounts/")


def test_prompt_includes_context_and_level():
    messages = build_qa_prompt("What is a front?", "foundation", ["chunk one", "chunk two"])
    system = messages[0]
    user = messages[1]
    assert system["role"] == "system"
    assert "FOUNDATION" in system["content"].upper()
    assert "cite" in system["content"].lower()
    assert ABSTAIN_MESSAGE in system["content"]  # abstain text lives in the system rule
    assert "Abstain message:" not in user["content"]  # never suggested to the model
    assert "[1]" in user["content"] and "[2]" in user["content"]
    assert "chunk one" in user["content"] and "chunk two" in user["content"]
    assert "What is a front?" in user["content"]


def test_prompt_varies_by_level():
    foundation = build_qa_prompt("q", "foundation", ["c"])[0]["content"]
    advanced = build_qa_prompt("q", "advanced", ["c"])[0]["content"]
    assert foundation != advanced
    assert "analog" in foundation.lower() or "simple" in foundation.lower()
    assert "rigor" in advanced.lower() or "connect" in advanced.lower()


def test_abstain_message_defined():
    assert "cannot" in ABSTAIN_MESSAGE.lower()
    assert ABSTAIN_MESSAGE.strip()
