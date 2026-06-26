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


def test_provision_skills_copies_into_workspace(tmp_path):
    from agent.builder import _provision_skills

    settings = Settings(_env_file=None, workspace_dir=str(tmp_path))
    sources = _provision_skills(settings)
    assert sources == ["/skills"]
    # the bundled skills are now under the workspace-backed location
    copied = {p.name for p in (tmp_path / "skills").iterdir() if (p / "SKILL.md").is_file()}
    assert {"deep-research", "data-analysis", "web-summarize", "fact-check"} <= copied


def test_build_agent_provisions_skills(tmp_path):
    settings = Settings(
        _env_file=None, groq_api_key="dummy", workspace_dir=str(tmp_path)
    )
    build_agent(settings)
    # build_agent should have mirrored the skills into the workspace
    assert (tmp_path / "skills" / "deep-research" / "SKILL.md").is_file()
