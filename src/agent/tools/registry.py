"""Tool registry — the extension point for the agent's capabilities.

Each tool module defines a *factory* ``(settings) -> tool | [tools]`` and
registers it with ``@register_tool``. ``get_tools(settings)`` builds them all,
skipping any that raise :class:`ToolUnavailable` (e.g. an optional dependency or
service is missing). Adding a capability is therefore a one-file change: drop a
module in ``agent/tools/`` and decorate its factory — nothing else is touched.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:  # pragma: no cover
    from langchain_core.tools import BaseTool

    from agent.config import Settings

logger = logging.getLogger(__name__)

ToolFactory = Callable[["Settings"], Union["BaseTool", list["BaseTool"]]]

# Registration order is preserved so tool listing is deterministic.
_FACTORIES: list[ToolFactory] = []


class ToolUnavailable(Exception):
    """Raised by a factory when its tool cannot be built (dep/service missing)."""


def register_tool(factory: ToolFactory) -> ToolFactory:
    """Register a tool factory. Use as a decorator on a module-level function."""
    _FACTORIES.append(factory)
    return factory


def clear_registry() -> None:
    """Test helper: empty the registry."""
    _FACTORIES.clear()


def registered_factories() -> list[ToolFactory]:
    return list(_FACTORIES)


# Modules to import so their factories self-register. Heavy/optional deps are
# imported lazily *inside* each factory, so importing the module stays cheap and
# a missing dependency only disables that one tool.
_BUILTIN_MODULES = [
    "agent.tools.datetime_tool",
    "agent.tools.calculator",
    "agent.tools.http_request",
    "agent.tools.weather",
    "agent.tools.document_parser",
    "agent.tools.web_search",
    "agent.tools.web_scrape",
    "agent.tools.code_sandbox",
]


def load_builtin_tools() -> None:
    """Import all built-in tool modules so they register (idempotent)."""
    import importlib

    for mod in _BUILTIN_MODULES:
        try:
            importlib.import_module(mod)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("could not import tool module %s: %s", mod, exc)


def build_tools(settings: "Settings", factories: list[ToolFactory]) -> list["BaseTool"]:
    """Build the given *factories* for *settings*; skip unavailable ones."""
    tools: list[BaseTool] = []
    for factory in factories:
        try:
            built = factory(settings)
        except ToolUnavailable as exc:
            logger.warning("tool %s unavailable: %s", factory.__name__, exc)
            continue
        except Exception as exc:  # pragma: no cover - defensive
            logger.error("tool %s failed to build: %s", factory.__name__, exc)
            continue
        tools.extend(built if isinstance(built, list) else [built])
    return tools


def get_tools(settings: "Settings") -> list["BaseTool"]:
    """Import built-in tool modules, then build every registered tool."""
    load_builtin_tools()
    return build_tools(settings, registered_factories())
