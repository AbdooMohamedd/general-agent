"""Model provider factory.

Turns the configured provider + model name into a LangChain chat model. All
provider-specific knowledge lives here, so switching providers is purely a
matter of changing ``.env`` (``MODEL_PROVIDER`` / ``MODEL_NAME``).

Supported providers: ``groq`` (default), ``openrouter``, ``openai``,
``deepseek``, ``ollama``. Provider SDKs are imported lazily so a missing
optional dependency never breaks unrelated code paths.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .config import ModelProvider, Settings, get_settings

if TYPE_CHECKING:  # pragma: no cover
    from langchain_core.language_models.chat_models import BaseChatModel

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class MissingApiKeyError(RuntimeError):
    """Raised when the selected provider has no API key configured."""


def _load_chat_class(provider: ModelProvider) -> type:
    """Lazily import and return the chat-model class for *provider*."""
    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq
    if provider in ("openrouter", "openai"):
        from langchain_openai import ChatOpenAI

        return ChatOpenAI
    if provider == "deepseek":
        from langchain_deepseek import ChatDeepSeek

        return ChatDeepSeek
    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama
    raise ValueError(f"unknown model provider: {provider!r}")


def _build_kwargs(provider: ModelProvider, model_name: str, settings: Settings) -> dict[str, Any]:
    """Construct the provider-specific constructor kwargs."""
    if provider == "groq":
        return {"model": model_name, "api_key": settings.groq_api_key}
    if provider == "openrouter":
        return {
            "model": model_name,
            "api_key": settings.openrouter_api_key,
            "base_url": OPENROUTER_BASE_URL,
        }
    if provider == "openai":
        return {"model": model_name, "api_key": settings.openai_api_key}
    if provider == "deepseek":
        return {"model": model_name, "api_key": settings.deepseek_api_key}
    if provider == "ollama":
        return {"model": model_name, "base_url": settings.ollama_base_url}
    raise ValueError(f"unknown model provider: {provider!r}")


def _require_key(provider: ModelProvider, settings: Settings) -> None:
    if provider != "ollama" and not settings.api_key_for(provider):
        raise MissingApiKeyError(
            f"No API key configured for provider {provider!r}. "
            f"Set the matching *_API_KEY in your .env (see .env.example)."
        )


def build_model(
    settings: Settings | None = None,
    *,
    provider: ModelProvider | None = None,
    model_name: str | None = None,
) -> "BaseChatModel":
    """Build the chat model for the (optionally overridden) provider/model.

    Defaults come from ``settings`` (``MODEL_PROVIDER`` / ``MODEL_NAME``).
    """
    settings = settings or get_settings()
    provider = provider or settings.model_provider
    model_name = model_name or settings.model_name

    _require_key(provider, settings)
    chat_class = _load_chat_class(provider)
    return chat_class(**_build_kwargs(provider, model_name, settings))


def build_fallback_model(settings: Settings | None = None) -> "BaseChatModel | None":
    """Build the configured fallback model, or ``None`` if none is set."""
    settings = settings or get_settings()
    if not settings.fallback_provider:
        return None
    return build_model(
        settings,
        provider=settings.fallback_provider,
        model_name=settings.fallback_model or settings.model_name,
    )
