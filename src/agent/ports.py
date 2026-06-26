"""Adaptive port selection.

Used by ``run.sh`` to pick a host port for SearXNG: try the preferred port and,
if it is already taken, walk upward to the next free one. This lets the stack
adapt to whatever is already running on the machine.
"""

from __future__ import annotations

import socket


def is_port_free(port: int, host: str = "127.0.0.1") -> bool:
    """Return True if *port* can be bound on *host* right now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def find_free_port(preferred: int, host: str = "127.0.0.1", max_tries: int = 100) -> int:
    """Return *preferred* if free, otherwise the next free port above it.

    Raises ``RuntimeError`` if no free port is found within ``max_tries``.
    """
    if preferred < 1 or preferred > 65535:
        raise ValueError(f"preferred port out of range: {preferred}")

    for candidate in range(preferred, min(preferred + max_tries, 65536)):
        if is_port_free(candidate, host):
            return candidate
    raise RuntimeError(
        f"no free port found in range {preferred}..{preferred + max_tries - 1}"
    )


if __name__ == "__main__":  # pragma: no cover - tiny CLI used by run.sh
    import sys

    requested = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(find_free_port(requested))
