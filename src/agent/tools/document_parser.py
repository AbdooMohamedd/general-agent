"""Document parser tool — convert local files to markdown via MarkItDown.

Handles PDF, DOCX, PPTX, XLSX, CSV, HTML, images, etc. The agent can use this
to read files it downloaded or files placed in its workspace.
"""

from __future__ import annotations

import os

from langchain_core.tools import tool

from agent.config import Settings

from .registry import register_tool

MAX_CHARS = 16000


def _parse(path: str) -> str:
    if not os.path.exists(path):
        return f"Error: file not found: {path}"
    try:
        from markitdown import MarkItDown
    except ImportError as exc:  # pragma: no cover - exercised via ToolUnavailable
        raise RuntimeError("markitdown is not installed") from exc

    md = MarkItDown()
    result = md.convert(path)
    text = result.text_content or ""
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + f"\n…[truncated, {len(result.text_content)} chars total]"
    return text or "(document produced no extractable text)"


@register_tool
def make_document_parser_tool(settings: Settings):
    """Factory for the document parser tool.

    Skipped gracefully if MarkItDown is not installed.
    """
    try:
        import markitdown  # noqa: F401
    except ImportError as exc:
        from .registry import ToolUnavailable

        raise ToolUnavailable("markitdown not installed") from exc

    @tool
    def parse_document(path: str) -> str:
        """Read a local document (PDF/DOCX/XLSX/CSV/HTML/image/…) as markdown text.

        Pass a file path inside the agent workspace. Use this to extract the
        contents of files for analysis or summarization.
        """
        return _parse(path)

    return parse_document
