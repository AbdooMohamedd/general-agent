"""Terminal entrypoint.

Usage:
    python -m agent.main "your task here"
    python -m agent.main          # then type the task at the prompt

Streams the agent's work live (plan, tool calls, results) and prints a clear
final answer. No UI, no server.
"""

from __future__ import annotations

import sys

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from .config import get_settings

console = Console()


def _read_task(argv: list[str]) -> str:
    task = " ".join(argv).strip()
    if task:
        return task
    try:
        return console.input("[bold cyan]Task ›[/] ").strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def _truncate(text: str, limit: int = 500) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[:limit] + "…"


def _render_update(node: str, update: dict, final_holder: list[str]) -> None:
    """Render the messages produced by one graph node update."""
    messages = update.get("messages") if isinstance(update, dict) else None
    if not messages:
        return
    for msg in messages:
        msg_type = getattr(msg, "type", "")
        content = getattr(msg, "content", "")
        if isinstance(content, list):  # content blocks
            content = " ".join(
                b.get("text", "") for b in content if isinstance(b, dict)
            )

        tool_calls = getattr(msg, "tool_calls", None)
        if msg_type == "ai" and tool_calls:
            for call in tool_calls:
                name = call.get("name", "tool")
                args = _truncate(str(call.get("args", {})), 200)
                console.print(f"  [yellow]🔧 {name}[/] [dim]{args}[/]")
            if content and content.strip():
                console.print(f"  [blue]🤖[/] {_truncate(content, 600)}")
        elif msg_type == "ai":
            if content and content.strip():
                console.print(f"  [blue]🤖[/] {_truncate(content, 600)}")
                final_holder.append(content)
        elif msg_type == "tool":
            name = getattr(msg, "name", "tool")
            console.print(f"  [green]→ {name}[/] [dim]{_truncate(str(content), 300)}[/]")


def _stream(agent, inputs: dict, final_holder: list[str], config: dict | None = None) -> None:
    """Stream one agent run, rendering updates and collecting the final answer."""
    kwargs = {"stream_mode": "updates"}
    if config is not None:
        kwargs["config"] = config
    for chunk in agent.stream(inputs, **kwargs):
        for node, update in chunk.items():
            _render_update(node, update, final_holder)


def _answer(settings, agent, task: str, *, config: dict | None = None, checkpointer=None) -> int:
    """Run one task on *agent*, with fallback retry, and print the answer."""
    from .builder import build_agent

    final_holder: list[str] = []
    inputs = {"messages": [{"role": "user", "content": task}]}
    try:
        _stream(agent, inputs, final_holder, config)
    except KeyboardInterrupt:
        console.print("\n[red]Interrupted.[/]")
        return 130
    except Exception as exc:
        # Try the configured fallback provider once before giving up.
        if settings.fallback_provider:
            console.print(
                f"\n[yellow]Primary model failed ({exc}). "
                f"Retrying with fallback {settings.fallback_provider}:"
                f"{settings.fallback_model or settings.model_name}…[/]\n"
            )
            try:
                fb_agent = build_agent(settings, use_fallback=True, checkpointer=checkpointer)
                final_holder.clear()
                _stream(fb_agent, inputs, final_holder, config)
            except Exception as exc2:
                console.print(f"\n[red]Fallback also failed:[/] {exc2}")
                return 1
        else:
            console.print(f"\n[red]Agent error:[/] {exc}")
            return 1

    console.print()
    answer = final_holder[-1] if final_holder else "(no final answer produced)"
    console.print(Panel(Markdown(answer), title="Answer", border_style="green"))
    return 0


def run(task: str) -> int:
    """Run a single task once (non-interactive)."""
    from .builder import build_agent
    from .models import MissingApiKeyError

    settings = get_settings()
    try:
        agent = build_agent(settings)
    except MissingApiKeyError as exc:
        console.print(f"[red]Configuration error:[/] {exc}")
        return 2

    console.print(Panel(task, title="Task", border_style="cyan"))
    console.print(
        f"[dim]model: {settings.model_provider}:{settings.model_name} · "
        f"sandbox: {settings.sandbox_backend}[/]\n"
    )
    return _answer(settings, agent, task)


def _make_checkpointer():
    """In-memory checkpointer so the chat remembers earlier turns (best effort)."""
    try:
        from langgraph.checkpoint.memory import InMemorySaver

        return InMemorySaver()
    except Exception:  # pragma: no cover - older langgraph
        try:
            from langgraph.checkpoint.memory import MemorySaver

            return MemorySaver()
        except Exception:
            return None


EXIT_WORDS = {"exit", "quit", ":q", "q"}


def chat(first_task: str | None = None) -> int:
    """Interactive chat loop: build the agent once, then keep taking tasks."""
    from .builder import build_agent
    from .models import MissingApiKeyError

    settings = get_settings()
    checkpointer = _make_checkpointer()
    try:
        agent = build_agent(settings, checkpointer=checkpointer)
    except MissingApiKeyError as exc:
        console.print(f"[red]Configuration error:[/] {exc}")
        return 2

    config = {"configurable": {"thread_id": "cli-session"}}
    console.print(
        Panel(
            "Interactive agent. Type a task and press Enter.\n"
            "It remembers the conversation. Type 'exit' or 'quit' (or Ctrl-D) to leave.",
            title="general-agent",
            border_style="cyan",
        )
    )
    console.print(
        f"[dim]model: {settings.model_provider}:{settings.model_name} · "
        f"sandbox: {settings.sandbox_backend}[/]\n"
    )

    pending = first_task
    while True:
        if pending:
            task, pending = pending.strip(), None
            console.print(f"[bold cyan]You ›[/] {task}")
        else:
            try:
                task = console.input("[bold cyan]You ›[/] ").strip()
            except (EOFError, KeyboardInterrupt):
                console.print("\n[dim]Bye.[/]")
                return 0
        if not task:
            continue
        if task.lower() in EXIT_WORDS:
            console.print("[dim]Bye.[/]")
            return 0
        _answer(settings, agent, task, config=config, checkpointer=checkpointer)
        console.print()


def main() -> None:
    # A single launch starts an interactive session. Any CLI args are treated as
    # the first task, after which the chat continues normally.
    first = " ".join(sys.argv[1:]).strip() or None
    raise SystemExit(chat(first_task=first))


if __name__ == "__main__":
    main()
