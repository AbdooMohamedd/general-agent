"""Application configuration loaded from environment / ``.env``.

This is the single source of truth for runtime settings. Components read the
typed :class:`Settings` object instead of touching ``os.environ`` directly, so
behaviour can be changed entirely through ``.env`` without code edits.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ModelProvider = Literal["groq", "openrouter", "openai", "deepseek", "ollama"]
SandboxBackendName = Literal["local_docker", "daytona", "beam"]


class Settings(BaseSettings):
    """Typed view over environment variables (see ``.env.example``)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ---- Model provider ----
    model_provider: ModelProvider = "groq"
    model_name: str = "openai/gpt-oss-120b"

    groq_api_key: str | None = None
    openrouter_api_key: str | None = None
    openai_api_key: str | None = None
    deepseek_api_key: str | None = None
    ollama_base_url: str = "http://host.docker.internal:11434"

    # Optional fallback when the primary provider is rate-limited.
    fallback_provider: ModelProvider | None = None
    fallback_model: str | None = None

    # ---- Sandbox ----
    sandbox_backend: SandboxBackendName = "local_docker"
    sandbox_image: str = "general-agent-sandbox:latest"
    sandbox_timeout_seconds: int = 60
    sandbox_memory: str = "512m"
    sandbox_cpus: str = "1.0"
    # Absolute HOST path of the workspace, bind-mounted into the local sandbox so
    # files the agent's code generates (PDFs, charts, …) persist on the machine.
    # Set by run.sh / run.ps1. Empty = sandbox stays fully ephemeral (no host fs).
    host_workspace_dir: str | None = None
    daytona_api_key: str | None = None
    daytona_api_url: str = "https://app.daytona.io/api"
    beam_token: str | None = None

    # ---- Services / runtime ----
    searxng_url: str = "http://searxng:8080"
    searxng_port: int = 8080
    http_tool_allowlist: str = ""  # comma-separated hosts; empty = allow all public
    workspace_dir: str = "./workspace"
    log_level: str = "INFO"

    @field_validator("fallback_provider", "fallback_model", mode="before")
    @classmethod
    def _blank_to_none(cls, value):
        """Treat empty env values (e.g. ``FALLBACK_PROVIDER=``) as unset."""
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    # ---- Derived helpers ----
    def api_key_for(self, provider: ModelProvider) -> str | None:
        """Return the configured API key for *provider* (None for ollama)."""
        return {
            "groq": self.groq_api_key,
            "openrouter": self.openrouter_api_key,
            "openai": self.openai_api_key,
            "deepseek": self.deepseek_api_key,
            "ollama": None,
        }[provider]

    def allowlist_hosts(self) -> list[str]:
        """Parsed, lower-cased HTTP allowlist (empty list = no restriction)."""
        return [h.strip().lower() for h in self.http_tool_allowlist.split(",") if h.strip()]


@lru_cache
def get_settings() -> Settings:
    """Process-wide cached settings instance."""
    return Settings()
