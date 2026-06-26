"""Pluggable code-execution sandbox backends.

All backends implement the :class:`~agent.sandbox.base.SandboxBackend` ABC.
``get_sandbox(settings)`` returns the backend named by ``SANDBOX_BACKEND``
(default ``local_docker``). Swapping backends never touches tool code.
"""

from __future__ import annotations

from agent.config import Settings

from .base import ExecResult, SandboxBackend, SandboxUnavailable

__all__ = ["ExecResult", "SandboxBackend", "SandboxUnavailable", "get_sandbox"]


def get_sandbox(settings: Settings) -> SandboxBackend:
    """Instantiate the configured sandbox backend (``SANDBOX_BACKEND``)."""
    name = settings.sandbox_backend
    if name == "local_docker":
        from .local_docker import LocalDockerSandbox

        return LocalDockerSandbox(settings)
    if name == "daytona":
        from .daytona_backend import DaytonaSandbox

        return DaytonaSandbox(settings)
    if name == "beam":
        from .beam_backend import BeamSandbox

        return BeamSandbox(settings)
    raise SandboxUnavailable(f"unknown sandbox backend: {name!r}")
