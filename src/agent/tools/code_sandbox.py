"""Code sandbox tool — lets the agent write and run code in isolation.

Delegates to the configured :class:`SandboxBackend` (default: local Docker).
The tool is always registered; if the backend can't initialize at call time it
returns a clear error instead of crashing the agent.
"""

from __future__ import annotations

from langchain_core.tools import tool

from agent.config import Settings

from .registry import register_tool


def _execute(settings: Settings, *, code: str | None = None, shell: str | None = None) -> str:
    from agent.sandbox import SandboxUnavailable, get_sandbox

    try:
        sandbox = get_sandbox(settings)
    except SandboxUnavailable as exc:
        return f"Error: code sandbox unavailable: {exc}"

    try:
        result = sandbox.run_code(code) if code is not None else sandbox.run_shell(shell)
        return result.format()
    except Exception as exc:  # pragma: no cover - defensive
        return f"Error: sandbox execution failed: {exc}"
    finally:
        sandbox.cleanup()


@register_tool
def make_code_sandbox_tools(settings: Settings):
    """Factory returning the run_python (and run_shell) sandbox tools."""

    if settings.host_workspace_dir:
        persist_note = (
            " Files you save to the current working directory (e.g. "
            "open('report.pdf','wb')) are kept on the user's machine — write "
            "outputs there, not to /tmp."
        )
    else:
        persist_note = " The filesystem is ephemeral; anything written is discarded after the run."

    @tool
    def run_python(code: str) -> str:
        """Execute Python code in a secure, isolated sandbox and return output.

        Use this to compute, analyze data, test logic, or produce results —
        rather than guessing. The sandbox has no network access and is reset
        every call. Print what you want to see (stdout is captured).
        """
        return _execute(settings, code=code)

    @tool
    def run_shell(command: str) -> str:
        """Run a shell command in the isolated sandbox and return its output.

        Useful for quick file/data operations. No network; reset every call.
        """
        return _execute(settings, shell=command)

    # Tell the model whether generated files persist, without hardcoding this
    # into the static docstring (it depends on runtime configuration).
    run_python.description += persist_note
    run_shell.description += persist_note

    return [run_python, run_shell]
