"""Assemble the deep agent from its parts.

This is the one place that wires together the model, tools, skills, memory, and
system prompt into a ``deepagents`` agent. Each part is owned by its own module,
so this file stays small and changing a part doesn't ripple here.
"""

from __future__ import annotations

from pathlib import Path

from .config import Settings, get_settings
from .models import build_fallback_model, build_model
from .tools.registry import get_tools

_PKG_DIR = Path(__file__).resolve().parent
PROMPT_PATH = _PKG_DIR / "prompts" / "system_prompt.md"
SKILLS_DIR = _PKG_DIR / "skills"


def load_system_prompt() -> str:
    """Read the system prompt from its dedicated file."""
    return PROMPT_PATH.read_text(encoding="utf-8")


def _skill_paths() -> list[str]:
    """Absolute paths of skill folders that contain a SKILL.md (if any)."""
    if not SKILLS_DIR.is_dir():
        return []
    skills = [str(p) for p in sorted(SKILLS_DIR.iterdir()) if (p / "SKILL.md").is_file()]
    return skills


def build_agent(settings: Settings | None = None, *, use_fallback: bool = False):
    """Build and return the compiled deep agent (a LangGraph graph).

    With ``use_fallback=True`` the agent is built on the configured fallback
    provider/model instead of the primary (used by the CLI to retry when the
    primary provider errors, e.g. rate limits).
    """
    from deepagents import create_deep_agent
    from deepagents.backends.filesystem import FilesystemBackend

    settings = settings or get_settings()

    if use_fallback:
        model = build_fallback_model(settings)
        if model is None:
            raise RuntimeError("no fallback provider configured (set FALLBACK_PROVIDER)")
    else:
        model = build_model(settings)
    tools = get_tools(settings)
    # virtual_mode=True confines the agent's file tools to the workspace
    # (blocks absolute paths and '..' escapes) — a guardrail, not full isolation.
    backend = FilesystemBackend(root_dir=settings.workspace_dir, virtual_mode=True)
    skills = _skill_paths()

    return create_deep_agent(
        model=model,
        tools=tools,
        system_prompt=load_system_prompt(),
        backend=backend,
        skills=skills or None,
    )
