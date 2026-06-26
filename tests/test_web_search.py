from agent.tools.web_search import _format_results


def test_format_empty():
    assert _format_results({"results": []}, 5) == "No results found."
    assert _format_results({}, 5) == "No results found."


def test_format_limits_and_shapes_results():
    payload = {
        "results": [
            {"title": "A", "url": "https://a.test", "content": "alpha"},
            {"title": "B", "url": "https://b.test", "content": "beta"},
            {"title": "C", "url": "https://c.test", "content": "gamma"},
        ]
    }
    out = _format_results(payload, 2)
    assert "1. A" in out and "https://a.test" in out and "alpha" in out
    assert "2. B" in out
    assert "C" not in out  # limited to 2


def test_format_truncates_long_snippet():
    payload = {"results": [{"title": "T", "url": "u", "content": "x" * 1000}]}
    out = _format_results(payload, 1)
    assert "…" in out
    assert len(out) < 1000
