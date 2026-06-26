"""Sandbox backend interface.

All sandbox implementations conform to :class:`SandboxBackend`, so the code
sandbox tool is agnostic to where code actually runs (a local throwaway Docker
container, Daytona, Beam, …). Selecting a backend is an env-var change only.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

MAX_OUTPUT_CHARS = 8000


class SandboxUnavailable(RuntimeError):
    """Raised when a backend cannot be initialized (missing dep/key/service)."""


@dataclass
class ExecResult:
    """Result of running code or a shell command in a sandbox."""

    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0

    def format(self) -> str:
        """Render a compact, LLM-friendly summary of the execution."""

        def _clip(text: str) -> str:
            text = text or ""
            if len(text) > MAX_OUTPUT_CHARS:
                return text[:MAX_OUTPUT_CHARS] + f"\n…[truncated, {len(text)} chars]"
            return text

        parts = [f"exit_code: {self.exit_code}"]
        if self.stdout.strip():
            parts.append(f"stdout:\n{_clip(self.stdout)}")
        if self.stderr.strip():
            parts.append(f"stderr:\n{_clip(self.stderr)}")
        if len(parts) == 1:
            parts.append("(no output)")
        return "\n".join(parts)


class SandboxBackend(ABC):
    """Abstract code-execution sandbox."""

    @abstractmethod
    def run_code(self, code: str) -> ExecResult:
        """Execute Python *code* and return its result."""

    @abstractmethod
    def run_shell(self, command: str) -> ExecResult:
        """Execute a shell *command* and return its result."""

    def cleanup(self) -> None:
        """Release any resources (no-op for stateless backends)."""
