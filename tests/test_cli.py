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


def test_run_handles_missing_key(monkeypatch):
    from agent.models import MissingApiKeyError

    def boom(settings):
        raise MissingApiKeyError("no key")

    monkeypatch.setattr("agent.builder.build_agent", boom)
    assert cli.run("task") == 2
