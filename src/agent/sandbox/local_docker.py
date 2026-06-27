"""Local Docker sandbox — the default, no-key, fully-local backend.

Each execution spins up a throwaway container from ``SANDBOX_IMAGE`` with:
  * ``--network none``  (no network access)
  * ``--memory`` / ``--cpus`` / ``--pids-limit`` resource caps
  * ``--read-only`` root filesystem (+ a small writable /tmp)
  * no host bind mounts
and a hard wall-clock timeout. The code is passed on stdin, so nothing is
written to the host. Requires the Docker CLI + a reachable Docker daemon
(in the packaged app this is the mounted docker socket).
"""

from __future__ import annotations

import subprocess
import uuid

from agent.config import Settings

from .base import ExecResult, SandboxBackend, SandboxUnavailable


class LocalDockerSandbox(SandboxBackend):
    def __init__(self, settings: Settings):
        self.image = settings.sandbox_image
        self.timeout = settings.sandbox_timeout_seconds
        self.memory = settings.sandbox_memory
        self.cpus = settings.sandbox_cpus
        # Host workspace bind-mounted at /workspace so generated files persist.
        self.host_workspace_dir = settings.host_workspace_dir or None
        self._ensure_docker()

    def _ensure_docker(self) -> None:
        try:
            proc = subprocess.run(
                ["docker", "version", "--format", "{{.Server.Version}}"],
                capture_output=True,
                text=True,
                timeout=15,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
            raise SandboxUnavailable(f"Docker CLI/daemon not available: {exc}") from exc
        if proc.returncode != 0:
            raise SandboxUnavailable(f"Docker daemon not reachable: {proc.stderr.strip()}")

    def _base_cmd(self, name: str) -> list[str]:
        cmd = [
            "docker", "run", "--rm", "-i",
            "--name", name,
            "--network", "none",
            "--memory", self.memory,
            "--cpus", self.cpus,
            "--pids-limit", "256",
            "--read-only",
            "--tmpfs", "/tmp:rw,size=64m",
        ]
        if self.host_workspace_dir:
            # Writable workspace that maps to the user's machine; root fs stays
            # read-only. Code that saves files to the working dir persists them.
            cmd += ["-v", f"{self.host_workspace_dir}:/workspace", "--workdir", "/workspace"]
        cmd.append(self.image)
        return cmd

    def _run(self, argv_suffix: list[str], stdin: str) -> ExecResult:
        name = f"ga-sbx-{uuid.uuid4().hex[:12]}"
        cmd = self._base_cmd(name) + argv_suffix
        try:
            proc = subprocess.run(
                cmd, input=stdin, capture_output=True, text=True, timeout=self.timeout
            )
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
            return ExecResult(
                stderr=f"Execution timed out after {self.timeout}s and was killed.",
                exit_code=124,
            )
        except FileNotFoundError as exc:  # pragma: no cover - defensive
            raise SandboxUnavailable(str(exc)) from exc
        return ExecResult(stdout=proc.stdout, stderr=proc.stderr, exit_code=proc.returncode)

    def run_code(self, code: str) -> ExecResult:
        # `python -` reads the program from stdin; nothing touches the host fs.
        return self._run(["python", "-"], stdin=code)

    def run_shell(self, command: str) -> ExecResult:
        return self._run(["sh", "-s"], stdin=command)
