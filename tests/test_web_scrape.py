import asyncio

from agent.tools.web_scrape import _extract_markdown, _run_async


class _MdObj:
    raw_markdown = "# Heading\nbody"


class _ResultStr:
    markdown = "plain markdown"


class _ResultObj:
    markdown = _MdObj()


class _ResultNone:
    markdown = None


def test_extract_markdown_from_string():
    assert _extract_markdown(_ResultStr()) == "plain markdown"


def test_extract_markdown_from_object():
    assert _extract_markdown(_ResultObj()) == "# Heading\nbody"


def test_extract_markdown_none():
    assert _extract_markdown(_ResultNone()) == ""


def test_run_async_no_running_loop():
    async def coro():
        return 21 * 2

    assert _run_async(coro()) == 42


async def test_run_async_inside_running_loop():
    # We're already inside an event loop here (pytest-asyncio); the helper must
    # still work by offloading to a worker thread.
    async def coro():
        await asyncio.sleep(0)
        return "ok"

    assert _run_async(coro()) == "ok"
