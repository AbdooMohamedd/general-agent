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


def test_local_docker_mounts_workspace_when_configured(monkeypatch):
    from agent.sandbox.local_docker import LocalDockerSandbox

    monkeypatch.setattr(LocalDockerSandbox, "_ensure_docker", lambda self: None)
    host = r"D:\some\host\workspace"
    sb = LocalDockerSandbox(
        Settings(_env_file=None, sandbox_image="img:latest", host_workspace_dir=host)
    )
    cmd = sb._base_cmd("ga-sbx-test")
    assert "-v" in cmd
    assert f"{host}:/workspace" in cmd
    assert cmd[cmd.index("--workdir") + 1] == "/workspace"
    # network isolation is preserved even with the mount
    assert cmd[cmd.index("--network") + 1] == "none"


def test_local_docker_no_mount_when_unset(monkeypatch):
    from agent.sandbox.local_docker import LocalDockerSandbox

    monkeypatch.setattr(LocalDockerSandbox, "_ensure_docker", lambda self: None)
    sb = LocalDockerSandbox(Settings(_env_file=None, host_workspace_dir=None))
    cmd = sb._base_cmd("ga-sbx-test")
    assert "-v" not in cmd
    assert "--workdir" not in cmd
