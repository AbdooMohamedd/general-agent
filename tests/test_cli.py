from dataclasses import dataclass, field

from agent import main as cli


@dataclass
class FakeMsg:
    type: str
    content: str = ""
    tool_calls: list = field(default_factory=list)
    name: str = ""


def test_truncate():
    assert cli._truncate("a b   c") == "a b c"
    assert cli._truncate("x" * 100, 10).endswith("…")


def test_render_collects_final_answer():
    final: list[str] = []
    cli._render_update("agent", {"messages": [FakeMsg("ai", "The answer is 42")]}, final)
    assert final == ["The answer is 42"]


def test_render_tool_call_does_not_count_as_final():
    final: list[str] = []
    msg = FakeMsg("ai", "", tool_calls=[{"name": "web_search", "args": {"query": "x"}}])
    cli._render_update("agent", {"messages": [msg]}, final)
    assert final == []  # tool-calling step is not the final answer


def test_render_handles_tool_message():
    final: list[str] = []
    cli._render_update("tools", {"messages": [FakeMsg("tool", "result text", name="web_search")]}, final)
    assert final == []


def test_run_streams_and_prints_final(monkeypatch):
    class FakeAgent:
        def stream(self, inputs, stream_mode):
            yield {"agent": {"messages": [FakeMsg("ai", "", tool_calls=[{"name": "calculate", "args": {"expression": "6*7"}}])]}}
            yield {"tools": {"messages": [FakeMsg("tool", "42", name="calculate")]}}
            yield {"agent": {"messages": [FakeMsg("ai", "The result is 42.")]}}

    monkeypatch.setattr("agent.builder.build_agent", lambda settings: FakeAgent())
    rc = cli.run("what is 6*7?")
    assert rc == 0


def test_run_falls_back_on_primary_error(monkeypatch):
    from agent.config import Settings

    class FailingAgent:
        def stream(self, inputs, stream_mode):
            raise RuntimeError("rate limit")
            yield  # pragma: no cover

    class FallbackAgent:
        def stream(self, inputs, stream_mode):
            yield {"agent": {"messages": [FakeMsg("ai", "Fallback answered: 42")]}}

    def fake_build(settings, use_fallback=False, checkpointer=None):
        return FallbackAgent() if use_fallback else FailingAgent()

    monkeypatch.setattr("agent.builder.build_agent", fake_build)
    monkeypatch.setattr(
        cli, "get_settings",
        lambda: Settings(_env_file=None, groq_api_key="x",
                         fallback_provider="openai", fallback_model="gpt-5.4-mini",
                         openai_api_key="y"),
    )
    assert cli.run("do something") == 0


def test_run_no_fallback_returns_error(monkeypatch):
    from agent.config import Settings

    class FailingAgent:
        def stream(self, inputs, stream_mode):
            raise RuntimeError("boom")
            yield  # pragma: no cover

    monkeypatch.setattr(
        "agent.builder.build_agent",
        lambda settings, use_fallback=False, checkpointer=None: FailingAgent(),
    )
    monkeypatch.setattr(cli, "get_settings", lambda: Settings(_env_file=None, groq_api_key="x"))
    assert cli.run("do something") == 1


def _chat_settings():
    from agent.config import Settings

    return Settings(_env_file=None, groq_api_key="x")


class _ChatAgent:
    def stream(self, inputs, stream_mode, config=None):
        yield {"agent": {"messages": [FakeMsg("ai", "done")]}}


def test_chat_exits_on_quit(monkeypatch):
    monkeypatch.setattr(cli.console, "input", lambda *a, **k: "quit")
    monkeypatch.setattr(cli, "get_settings", _chat_settings)
    monkeypatch.setattr(cli, "_make_checkpointer", lambda: None)
    monkeypatch.setattr("agent.builder.build_agent", lambda settings, checkpointer=None: _ChatAgent())
    assert cli.chat() == 0


def test_chat_runs_multiple_turns_then_exits(monkeypatch):
    prompts = iter(["what is 6*7?", "and double it?", "exit"])
    monkeypatch.setattr(cli.console, "input", lambda *a, **k: next(prompts))
    monkeypatch.setattr(cli, "get_settings", _chat_settings)
    monkeypatch.setattr(cli, "_make_checkpointer", lambda: None)

    calls = {"n": 0}

    class CountingAgent(_ChatAgent):
        def stream(self, inputs, stream_mode, config=None):
            calls["n"] += 1
            yield from super().stream(inputs, stream_mode, config)

    monkeypatch.setattr("agent.builder.build_agent", lambda settings, checkpointer=None: CountingAgent())
    assert cli.chat() == 0
    assert calls["n"] == 2  # two tasks handled before 'exit'


def test_chat_first_task_then_eof(monkeypatch):
    def raise_eof(*a, **k):
        raise EOFError

    monkeypatch.setattr(cli.console, "input", raise_eof)
    monkeypatch.setattr(cli, "get_settings", _chat_settings)
    monkeypatch.setattr(cli, "_make_checkpointer", lambda: None)
    monkeypatch.setattr("agent.builder.build_agent", lambda settings, checkpointer=None: _ChatAgent())
    # first_task runs once, then EOF on the next prompt exits cleanly
    assert cli.chat(first_task="hello") == 0


def test_run_handles_missing_key(monkeypatch):
    from agent.models import MissingApiKeyError

    def boom(settings):
        raise MissingApiKeyError("no key")

    monkeypatch.setattr("agent.builder.build_agent", boom)
    assert cli.run("task") == 2
