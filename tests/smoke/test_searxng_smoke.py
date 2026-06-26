"""Live smoke test for SearXNG — skips automatically if the service is down.

Run against a SearXNG instance by exporting SEARXNG_URL (defaults to the value
in Settings). This proves the JSON API is enabled and the tool returns results.
"""

import os

import pytest

from agent.config import Settings
from agent.tools.web_search import make_web_search_tool


def _searxng_url() -> str:
    return os.environ.get("SEARXNG_URL", "http://localhost:8080")


@pytest.mark.smoke
def test_web_search_live():
    httpx = pytest.importorskip("httpx")
    url = _searxng_url()
    try:
        ping = httpx.get(f"{url}/search", params={"q": "test", "format": "json"}, timeout=10)
        ping.raise_for_status()
    except Exception as exc:  # pragma: no cover - environmental
        pytest.skip(f"SearXNG not reachable at {url}: {exc}")

    tool = make_web_search_tool(Settings(_env_file=None, searxng_url=url))
    out = tool.invoke({"query": "open source large language models", "num_results": 3})
    assert isinstance(out, str)
    assert "Error:" not in out
    assert "http" in out  # at least one result URL
