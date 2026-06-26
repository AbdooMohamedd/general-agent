"""Live smoke test for Crawl4AI headless scraping.

Skips if crawl4ai/chromium aren't installed. Verifies that a real page is
fetched headlessly and returned as markdown.
"""

import pytest

from agent.config import Settings


@pytest.mark.smoke
def test_read_url_live():
    pytest.importorskip("crawl4ai")
    from agent.tools.web_scrape import make_web_scrape_tool

    tool = make_web_scrape_tool(Settings(_env_file=None))
    out = tool.invoke({"url": "https://example.com"})
    assert isinstance(out, str)
    assert "Error:" not in out
    # example.com always contains this phrase
    assert "Example Domain" in out
