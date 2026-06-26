"""Assemble the deep agent from its parts.

This is the one place that wires together the model, tools, skills, memory, and
system prompt into a ``deepagents`` agent. Each part is owned by its own module,
so this file stays small and changing a part doesn't ripple here.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from .config import Settings, get_settings
from .models import build_fallback_model, build_model
from .tools.registry import get_tools

_PKG_DIR = Path(__file__).resolve().parent
PROMPT_PATH = _PKG_DIR / "prompts" / "system_prompt.md"
SKILLS_DIR = _PKG_DIR / "skills"
# Backend path (relative to the workspace root) where skills are exposed to the
# agent. deepagents loads skills as backend paths, so they must live under the
# workspace root that the FilesystemBackend is rooted at.
SKILLS_BACKEND_PATH = "/skills"


def load_system_prompt() -> str:
    """Read the system prompt from its dedicated file."""
    return PROMPT_PATH.read_text(encoding="utf-8")


def _skill_paths() -> list[str]:
    """Absolute paths of bundled skill folders that contain a SKILL.md (if any)."""
    if not SKILLS_DIR.is_dir():
        return []
    return [str(p) for p in sorted(SKILLS_DIR.iterdir()) if (p / "SKILL.md").is_file()]


def _provision_skills(settings: Settings) -> list[str] | None:
    """Copy bundled skills into the workspace so the (virtual) backend can load them.

    deepagents reads skills through the agent's filesystem backend, which is
    rooted at the workspace with ``virtual_mode=True``. We therefore mirror the
    packaged skills into ``<workspace>/skills`` (refreshed each build) and return
    the backend-relative source path. Returns ``None`` if there are no skills.
    """
    if not _skill_paths():
        return None
    workspace = Path(settings.workspace_dir)
    dest = workspace / "skills"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(SKILLS_DIR, dest)
    return [SKILLS_BACKEND_PATH]


def build_agent(
    settings: Settings | None = None,
    *,
    use_fallback: bool = False,
    checkpointer=None,
):
    """Build and return the compiled deep agent (a LangGraph graph).

    With ``use_fallback=True`` the agent is built on the configured fallback
    provider/model instead of the primary (used by the CLI to retry when the
    primary provider errors, e.g. rate limits). Pass a ``checkpointer`` to give
    the agent memory across turns (used by the interactive chat loop).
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
    skills = _provision_skills(settings)
    # virtual_mode=True confines the agent's file tools to the workspace
    # (blocks absolute paths and '..' escapes) — a guardrail, not full isolation.
    backend = FilesystemBackend(root_dir=settings.workspace_dir, virtual_mode=True)

    return create_deep_agent(
        model=model,
        tools=tools,
        system_prompt=load_system_prompt(),
        backend=backend,
        skills=skills,
        checkpointer=checkpointer,
    )
