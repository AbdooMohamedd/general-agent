"""Web search tool — queries a self-hosted SearXNG instance (JSON API, no key)."""

from __future__ import annotations

from langchain_core.tools import tool

from agent.config import Settings

from .registry import register_tool

MAX_SNIPPET = 300


def _format_results(payload: dict, num_results: int) -> str:
    results = (payload or {}).get("results", [])[:num_results]
    if not results:
        return "No results found."
    lines = []
    for i, r in enumerate(results, 1):
        snippet = (r.get("content") or "").strip().replace("\n", " ")
        if len(snippet) > MAX_SNIPPET:
            snippet = snippet[:MAX_SNIPPET] + "…"
        lines.append(f"{i}. {r.get('title', '(no title)')}\n   {r.get('url', '')}\n   {snippet}")
    return "\n".join(lines)


@register_tool
def make_web_search_tool(settings: Settings):
    """Factory for the web search tool."""
    base = settings.searxng_url.rstrip("/")

    @tool
    def web_search(query: str, num_results: int = 5) -> str:
        """Search the web and return the top results (title, URL, snippet).

        Use this to find relevant pages for a question. Then read the most
        promising URLs with the page-reading/scrape tool before answering, and
        cite the sources you used.
        """
        import httpx

        try:
            resp = httpx.get(
                f"{base}/search",
                params={"q": query, "format": "json"},
                timeout=20.0,
                headers={"Accept": "application/json"},
            )
            resp.raise_for_status()
            payload = resp.json()
        except Exception as exc:
            return f"Error: search failed ({exc}). Is the SearXNG service running?"
        return _format_results(payload, num_results)

    return web_search
