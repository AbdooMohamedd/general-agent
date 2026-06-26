"""Live smoke test for the local Docker sandbox.

Requires a Docker daemon and the sandbox image (SANDBOX_IMAGE). Skips cleanly
if Docker isn't reachable. Validates code execution AND network isolation.
"""

import pytest

from agent.config import Settings
from agent.sandbox import SandboxUnavailable, get_sandbox


def _sandbox():
    settings = Settings(_env_file=None, sandbox_backend="local_docker")
    try:
        return get_sandbox(settings)
    except SandboxUnavailable as exc:
        pytest.skip(f"local docker sandbox unavailable: {exc}")


@pytest.mark.smoke
def test_run_python_computes():
    sb = _sandbox()
    try:
        result = sb.run_code("print(6 * 7)")
    finally:
        sb.cleanup()
    assert result.exit_code == 0
    assert "42" in result.stdout


@pytest.mark.smoke
def test_run_python_captures_error():
    sb = _sandbox()
    try:
        result = sb.run_code("raise ValueError('boom')")
    finally:
        sb.cleanup()
    assert result.exit_code != 0
    assert "ValueError" in result.stderr


@pytest.mark.smoke
def test_network_is_isolated():
    # --network none means outbound connections must fail.
    sb = _sandbox()
    code = (
        "import socket\n"
        "try:\n"
        "    socket.create_connection(('1.1.1.1', 53), timeout=5)\n"
        "    print('NETWORK_OK')\n"
        "except Exception as e:\n"
        "    print('NETWORK_BLOCKED')\n"
    )
    try:
        result = sb.run_code(code)
    finally:
        sb.cleanup()
    assert "NETWORK_BLOCKED" in result.stdout
