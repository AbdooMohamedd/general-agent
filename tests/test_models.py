"""Model factory tests — no real SDKs needed; we patch the class loader."""

import pytest

from agent import models
from agent.config import Settings
from agent.models import (
    OPENROUTER_BASE_URL,
    MissingApiKeyError,
    build_fallback_model,
    build_model,
)


class FakeChat:
    """Stand-in chat model that just records the kwargs it was built with."""

    def __init__(self, **kwargs):
        self.kwargs = kwargs


@pytest.fixture
def patched_loader(monkeypatch):
    monkeypatch.setattr(models, "_load_chat_class", lambda provider: FakeChat)


def test_groq_default(patched_loader):
    s = Settings(_env_file=None, model_provider="groq", groq_api_key="g")
    m = build_model(s)
    assert m.kwargs == {"model": "openai/gpt-oss-120b", "api_key": "g"}


def test_openrouter_sets_base_url(patched_loader):
    s = Settings(
        _env_file=None,
        model_provider="openrouter",
        model_name="openai/gpt-oss-20b",
        openrouter_api_key="o",
    )
    m = build_model(s)
    assert m.kwargs["base_url"] == OPENROUTER_BASE_URL
    assert m.kwargs["api_key"] == "o"
    assert m.kwargs["model"] == "openai/gpt-oss-20b"


def test_deepseek(patched_loader):
    s = Settings(
        _env_file=None,
        model_provider="deepseek",
        model_name="deepseek-chat",
        deepseek_api_key="d",
    )
    assert build_model(s).kwargs == {"model": "deepseek-chat", "api_key": "d"}


def test_ollama_needs_no_key(patched_loader):
    s = Settings(_env_file=None, model_provider="ollama", model_name="llama3.2")
    m = build_model(s)
    assert m.kwargs == {"model": "llama3.2", "base_url": s.ollama_base_url}


def test_missing_key_raises(patched_loader):
    s = Settings(_env_file=None, model_provider="groq", groq_api_key=None)
    with pytest.raises(MissingApiKeyError):
        build_model(s)


def test_no_fallback_returns_none(patched_loader):
    s = Settings(_env_file=None, fallback_provider=None)
    assert build_fallback_model(s) is None


def test_fallback_builds_other_provider(patched_loader):
    s = Settings(
        _env_file=None,
        model_provider="groq",
        groq_api_key="g",
        fallback_provider="openrouter",
        fallback_model="openai/gpt-oss-20b",
        openrouter_api_key="o",
    )
    fb = build_fallback_model(s)
    assert fb.kwargs["base_url"] == OPENROUTER_BASE_URL
    assert fb.kwargs["model"] == "openai/gpt-oss-20b"


def test_unknown_provider_loader_raises():
    with pytest.raises(ValueError):
        models._load_chat_class("nope")  # type: ignore[arg-type]
