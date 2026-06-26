from agent.builder import _skill_paths, build_agent, load_system_prompt
from agent.config import Settings


def test_system_prompt_loads_and_is_focused():
    prompt = load_system_prompt().lower()
    assert prompt.strip()
    # Mentions the things that matter
    assert "plan" in prompt
    assert "security" in prompt or "guardrail" in prompt
    assert "skills" in prompt and "tools" in prompt


def test_system_prompt_has_no_hardcoded_tool_or_skill_names():
    prompt = load_system_prompt().lower()
    forbidden = [
        "web_search",
        "read_url",
        "run_python",
        "searxng",
        "crawl4ai",
        "daytona",
        "sympy",
        "open-meteo",
        "markitdown",
        "deep-research",
    ]
    leaked = [name for name in forbidden if name in prompt]
    assert not leaked, f"system prompt hardcodes capability names: {leaked}"


def test_build_agent_constructs(tmp_path):
    # A dummy key lets the model object construct without any network call;
    # building the graph never invokes the model.
    settings = Settings(
        _env_file=None,
        model_provider="groq",
        groq_api_key="dummy-key-not-used",
        workspace_dir=str(tmp_path),
    )
    agent = build_agent(settings)
    assert hasattr(agent, "invoke")
    assert hasattr(agent, "stream")


def test_skill_paths_empty_when_no_skills(monkeypatch, tmp_path):
    import agent.builder as b

    monkeypatch.setattr(b, "SKILLS_DIR", tmp_path)  # empty dir
    assert _skill_paths() == []
