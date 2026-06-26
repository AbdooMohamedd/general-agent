import pytest

from agent.config import Settings
from agent.sandbox import SandboxUnavailable, get_sandbox
from agent.sandbox.base import ExecResult


def test_execresult_format_basic():
    out = ExecResult(stdout="hello\n", exit_code=0).format()
    assert "exit_code: 0" in out
    assert "stdout:" in out and "hello" in out


def test_execresult_format_no_output():
    assert "(no output)" in ExecResult(exit_code=0).format()


def test_execresult_format_truncates():
    big = "x" * 20000
    out = ExecResult(stdout=big).format()
    assert "truncated" in out
    assert len(out) < 20000


def test_get_sandbox_unknown_backend():
    s = Settings(_env_file=None, sandbox_backend="local_docker")
    s.sandbox_backend = "nope"  # type: ignore[assignment]
    with pytest.raises(SandboxUnavailable):
        get_sandbox(s)


def test_daytona_requires_key():
    s = Settings(_env_file=None, sandbox_backend="daytona", daytona_api_key=None)
    with pytest.raises(SandboxUnavailable):
        get_sandbox(s)


def test_beam_requires_token():
    s = Settings(_env_file=None, sandbox_backend="beam", beam_token=None)
    with pytest.raises(SandboxUnavailable):
        get_sandbox(s)
