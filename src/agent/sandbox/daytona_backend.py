"""Daytona sandbox backend (optional).

Uses Daytona's free-tier cloud (or a self-hosted server) via the ``daytona``
SDK. Requires ``DAYTONA_API_KEY``. A fresh sandbox is created per backend
instance and removed on :meth:`cleanup`.
"""

from __future__ import annotations

from agent.config import Settings

from .base import ExecResult, SandboxBackend, SandboxUnavailable


class DaytonaSandbox(SandboxBackend):
    def __init__(self, settings: Settings):
        if not settings.daytona_api_key:
            raise SandboxUnavailable("DAYTONA_API_KEY is not set.")
        try:
            from daytona import Daytona, DaytonaConfig
        except ImportError as exc:
            raise SandboxUnavailable("daytona SDK not installed") from exc

        try:
            self._client = Daytona(
                DaytonaConfig(
                    api_key=settings.daytona_api_key,
                    api_url=settings.daytona_api_url,
                )
            )
            self._sandbox = self._client.create()
        except Exception as exc:  # network / auth errors
            raise SandboxUnavailable(f"could not create Daytona sandbox: {exc}") from exc

    def run_code(self, code: str) -> ExecResult:
        resp = self._sandbox.process.code_run(code)
        return ExecResult(
            stdout=getattr(resp, "result", "") or "",
            exit_code=int(getattr(resp, "exit_code", 0) or 0),
        )

    def run_shell(self, command: str) -> ExecResult:
        resp = self._sandbox.process.exec(command)
        return ExecResult(
            stdout=getattr(resp, "result", "") or "",
            exit_code=int(getattr(resp, "exit_code", 0) or 0),
        )

    def cleanup(self) -> None:
        try:
            self._sandbox.delete()
        except Exception:  # pragma: no cover - best effort
            pass
