"""Generic HTTP/REST tool — lets the agent call any public API or fetch a file.

Guardrails: optional host allowlist (``HTTP_TOOL_ALLOWLIST``) and an SSRF guard
that blocks requests to localhost / link-local / private / cloud-metadata
addresses. Responses are truncated to keep the context manageable.
"""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from langchain_core.tools import tool

from agent.config import Settings

from .registry import register_tool

MAX_BODY_CHARS = 8000
_BLOCKED_HOSTNAMES = {"localhost", "metadata.google.internal"}


def _is_blocked_ip(host: str) -> bool:
    """True if *host* resolves to a non-public address (SSRF guard)."""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False  # let the request fail normally on a bad host
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (
            ip.is_loopback
            or ip.is_private
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
        ):
            return True
    return False


def _check_url(url: str, allowlist: list[str]) -> str | None:
    """Return an error string if *url* is not permitted, else None."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return f"Only http/https URLs are allowed (got {parsed.scheme!r})."
    host = (parsed.hostname or "").lower()
    if not host:
        return "URL has no host."
    if allowlist and host not in allowlist:
        return f"Host {host!r} is not in the configured allowlist."
    if host in _BLOCKED_HOSTNAMES or _is_blocked_ip(host):
        return f"Host {host!r} is blocked (local/private/metadata address)."
    return None


@register_tool
def make_http_request_tool(settings: Settings):
    """Factory for the HTTP request tool."""
    allowlist = settings.allowlist_hosts()

    @tool
    def http_request(
        url: str,
        method: str = "GET",
        params: dict | None = None,
        json_body: dict | None = None,
        headers: dict | None = None,
    ) -> str:
        """Make an HTTP request to a public API/URL and return the response.

        Use for calling REST APIs or fetching small JSON/text resources. For
        reading article/web-page content prefer the dedicated scrape tool.
        Returns "STATUS <code>\\n<body>" (body truncated). Local/private hosts
        are blocked.
        """
        import httpx

        err = _check_url(url, allowlist)
        if err:
            return f"Error: {err}"
        try:
            resp = httpx.request(
                method.upper(),
                url,
                params=params,
                json=json_body,
                headers=headers,
                timeout=20.0,
                follow_redirects=True,
            )
        except Exception as exc:
            return f"Error: request failed: {exc}"

        body = resp.text
        if len(body) > MAX_BODY_CHARS:
            body = body[:MAX_BODY_CHARS] + f"\n…[truncated, {len(resp.text)} chars total]"
        return f"STATUS {resp.status_code}\n{body}"

    return http_request
