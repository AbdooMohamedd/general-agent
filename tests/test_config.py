from agent.config import Settings


def test_defaults_are_free_path(monkeypatch):
    # Ensure no ambient env leaks into the test.
    for var in ["MODEL_PROVIDER", "MODEL_NAME", "SANDBOX_BACKEND"]:
        monkeypatch.delenv(var, raising=False)
    s = Settings(_env_file=None)
    assert s.model_provider == "groq"
    assert s.model_name == "openai/gpt-oss-120b"
    assert s.sandbox_backend == "local_docker"


def test_api_key_lookup(monkeypatch):
    s = Settings(_env_file=None, groq_api_key="g-key", openai_api_key="o-key")
    assert s.api_key_for("groq") == "g-key"
    assert s.api_key_for("openai") == "o-key"
    assert s.api_key_for("ollama") is None
    assert s.api_key_for("deepseek") is None


def test_allowlist_parsing():
    s = Settings(_env_file=None, http_tool_allowlist="Example.com, api.github.com ,")
    assert s.allowlist_hosts() == ["example.com", "api.github.com"]


def test_allowlist_empty_means_no_restriction():
    s = Settings(_env_file=None, http_tool_allowlist="")
    assert s.allowlist_hosts() == []


def test_blank_fallback_is_treated_as_unset(monkeypatch):
    # Mirrors copying .env.example verbatim (FALLBACK_PROVIDER=).
    monkeypatch.setenv("FALLBACK_PROVIDER", "")
    monkeypatch.setenv("FALLBACK_MODEL", "")
    s = Settings(_env_file=None)
    assert s.fallback_provider is None
    assert s.fallback_model is None


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openrouter")
    monkeypatch.setenv("MODEL_NAME", "openai/gpt-oss-20b")
    s = Settings(_env_file=None)
    assert s.model_provider == "openrouter"
    assert s.model_name == "openai/gpt-oss-20b"
