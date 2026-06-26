import re

from agent.tools.datetime_tool import _now


def test_utc_returns_iso_and_human_readable():
    out = _now("UTC")
    assert "UTC" in out
    # ISO timestamp like 2026-06-26T12:34:56+00:00
    assert re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", out)


def test_named_timezone():
    out = _now("Europe/London")
    assert "Europe/London" in out


def test_unknown_timezone_message():
    assert _now("Mars/Olympus").startswith("Unknown timezone")
