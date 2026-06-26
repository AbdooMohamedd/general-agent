import socket

import pytest

from agent.ports import find_free_port, is_port_free


def _bind(host: str = "127.0.0.1") -> socket.socket:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((host, 0))
    s.listen(1)
    return s


def test_is_port_free_true_for_unused_port():
    # Grab an OS-assigned port, release it, and confirm it reads as free.
    s = _bind()
    port = s.getsockname()[1]
    s.close()
    assert is_port_free(port) is True


def test_is_port_free_false_for_occupied_port():
    s = _bind()
    port = s.getsockname()[1]
    try:
        assert is_port_free(port) is False
    finally:
        s.close()


def test_find_free_port_returns_preferred_when_free():
    s = _bind()
    port = s.getsockname()[1]
    s.close()
    assert find_free_port(port) == port


def test_find_free_port_skips_occupied_port():
    s = _bind()
    occupied = s.getsockname()[1]
    try:
        chosen = find_free_port(occupied)
        assert chosen != occupied
        assert chosen > occupied
        assert is_port_free(chosen)
    finally:
        s.close()


def test_find_free_port_rejects_out_of_range():
    with pytest.raises(ValueError):
        find_free_port(0)
