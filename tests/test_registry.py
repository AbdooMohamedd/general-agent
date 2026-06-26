from agent.config import Settings
from agent.tools.registry import (
    ToolUnavailable,
    build_tools,
    get_tools,
)

S = Settings(_env_file=None)


def test_build_tools_collects_results():
    def factory_one(settings):
        return "tool-a"

    def factory_two(settings):
        return ["tool-b", "tool-c"]  # a factory may return several tools

    assert build_tools(S, [factory_one, factory_two]) == ["tool-a", "tool-b", "tool-c"]


def test_build_tools_skips_unavailable():
    def ok(settings):
        return "ok"

    def missing(settings):
        raise ToolUnavailable("no dependency")

    assert build_tools(S, [missing, ok]) == ["ok"]


def test_build_tools_skips_unexpected_errors():
    def boom(settings):
        raise RuntimeError("kaboom")

    def ok(settings):
        return "ok"

    assert build_tools(S, [boom, ok]) == ["ok"]


def test_get_tools_includes_offline_tools():
    # Integration: importing the package registers the offline tools.
    names = {t.name for t in get_tools(S)}
    assert {"current_datetime", "calculate", "http_request", "get_weather"} <= names
