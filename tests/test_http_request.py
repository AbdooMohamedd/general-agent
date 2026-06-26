from agent.tools.http_request import _check_url


def test_rejects_non_http_scheme():
    assert "http/https" in _check_url("ftp://example.com", [])


def test_blocks_localhost():
    assert "blocked" in _check_url("http://localhost/admin", [])


def test_blocks_loopback_ip():
    assert "blocked" in _check_url("http://127.0.0.1:8080", [])


def test_blocks_cloud_metadata_ip():
    # 169.254.169.254 is link-local (cloud metadata endpoint)
    assert "blocked" in _check_url("http://169.254.169.254/latest/meta-data", [])


def test_allowlist_enforced():
    err = _check_url("https://evil.com/x", ["example.com"])
    assert "allowlist" in err


def test_allowlisted_host_passes():
    assert _check_url("https://example.com/x", ["example.com"]) is None


def test_public_host_passes_without_allowlist():
    assert _check_url("https://example.com/x", []) is None
