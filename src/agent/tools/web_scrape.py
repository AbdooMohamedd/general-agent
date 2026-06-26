"""Web scrape / page-reader tool — Crawl4AI in headless mode.

Crawl4AI drives a **headless** Chromium entirely in the backend (no visible
browser window) and returns clean markdown. Pages that need JavaScript still
render — just headlessly. This is the read step after `web_search` finds URLs.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor

from langchain_core.tools import tool

from agent.config import Settings

from .registry import ToolUnavailable, register_tool

MAX_CHARS = 12000


def _run_async(coro):
    """Run *coro* to completion whether or not an event loop is already active."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        # We're inside an event loop (e.g. async agent run) — use a worker thread.
        with ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()
    return asyncio.run(coro)


def _extract_markdown(result) -> str:
    """Normalize Crawl4AI's markdown field across versions."""
    md = getattr(result, "markdown", None)
    if md is None:
        return ""
    if isinstance(md, str):
        return md
    # Newer versions expose a MarkdownGenerationResult object.
    return getattr(md, "raw_markdown", None) or str(md)


async def _scrape(url: str) -> str:
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

    browser_cfg = BrowserConfig(headless=True, verbose=False)
    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        result = await crawler.arun(url=url, config=CrawlerRunConfig())
    if not getattr(result, "success", True):
        return f"Error: failed to load {url}: {getattr(result, 'error_message', 'unknown error')}"
    return _extract_markdown(result)


@register_tool
def make_web_scrape_tool(settings: Settings):
    """Factory for the page-reading tool. Disabled if Crawl4AI is unavailable."""
    try:
        import crawl4ai  # noqa: F401
    except ImportError as exc:
        raise ToolUnavailable("crawl4ai not installed") from exc

    @tool
    def read_url(url: str) -> str:
        """Fetch a web page and return its main content as clean markdown.

        Use after web_search to read a promising result. Runs a headless
        browser, so JavaScript-rendered pages work too. Returns markdown text
        (truncated for very long pages).
        """
        try:
            text = _run_async(_scrape(url))
        except Exception as exc:
            return f"Error: could not read {url}: {exc}"
        if len(text) > MAX_CHARS:
            text = text[:MAX_CHARS] + f"\n…[truncated, {len(text)} chars total]"
        return text or "(page produced no extractable content)"

    return read_url
