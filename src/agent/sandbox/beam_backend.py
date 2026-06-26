"""Beam sandbox backend (optional, best-effort).

Beam's runtime (``beta9``) is open-source (AGPL) and self-hostable, but its
sandbox setup is heavyweight (gVisor / cloud-oriented). This backend wires up
Beam's Sandbox API when the ``beam`` SDK is installed and a token is present;
it is provided as an opt-in alternative and is NOT part of the validated default
path (use ``local_docker`` for a no-key local sandbox).
"""

from __future__ import annotations

from agent.config import Settings

from .base import ExecResult, SandboxBackend, SandboxUnavailable


class BeamSandbox(SandboxBackend):
    def __init__(self, settings: Settings):
        if not settings.beam_token:
            raise SandboxUnavailable("BEAM_TOKEN is not set.")
        try:
            from beam import Sandbox  # type: ignore
        except ImportError as exc:
            raise SandboxUnavailable("beam SDK not installed") from exc

        try:
            self._instance = Sandbox().create()
        except Exception as exc:
            raise SandboxUnavailable(f"could not create Beam sandbox: {exc}") from exc

    def run_code(self, code: str) -> ExecResult:
        # Beam executes code via a shell process inside the sandbox.
        return self.run_shell(f"python -c {code!r}")

    def run_shell(self, command: str) -> ExecResult:
        proc = self._instance.process.run_code(command)  # type: ignore[attr-defined]
        return ExecResult(
            stdout=getattr(proc, "stdout", "") or "",
            stderr=getattr(proc, "stderr", "") or "",
            exit_code=int(getattr(proc, "exit_code", 0) or 0),
        )

    def cleanup(self) -> None:
        try:
            self._instance.terminate()  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover - best effort
            pass
