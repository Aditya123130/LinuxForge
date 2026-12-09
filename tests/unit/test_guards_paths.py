"""Host-protection guards and redaction edge cases (SAFE-01, SAFE-09, EVD-006)."""

from __future__ import annotations

import socket
from pathlib import Path
from typing import Any

import pytest

import linuxforge.safety.guards as guards
from linuxforge.core.errors import SafetyViolation

pytestmark = pytest.mark.unit


def test_require_unprivileged_refuses_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guards.os, "geteuid", lambda: 0)
    with pytest.raises(SafetyViolation, match="must not run as root"):
        guards.require_unprivileged()
    monkeypatch.setattr(guards.os, "geteuid", lambda: 1000)
    guards.require_unprivileged()


def test_ipv4_discovery_survives_resolver_and_proc_failures(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def no_resolver(*a: Any, **kw: Any) -> Any:
        raise socket.gaierror("no resolver")

    monkeypatch.setattr(guards.socket, "getaddrinfo", no_resolver)
    monkeypatch.setattr(guards, "Path", lambda _p: tmp_path / "absent")
    assert guards._host_ipv4_addresses() == []


def test_ipv4_discovery_filters_loopback_network_and_broadcast(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fib = tmp_path / "fib_trie"
    fib.write_text("  |-- 127.0.0.1\n  |-- 192.0.2.7\n  |-- 192.0.2.0\n  |-- 192.0.2.255\n  +-- 0.0.0.0/0\n")
    monkeypatch.setattr(guards.socket, "getaddrinfo", lambda *a, **kw: [(0, 0, 0, "", ("198.51.100.4", 0))])
    monkeypatch.setattr(guards, "Path", lambda _p: fib)
    assert guards._host_ipv4_addresses() == ["192.0.2.7", "198.51.100.4"]


def test_ipv6_discovery_skips_malformed_and_unreadable(tmp_path: Path) -> None:
    assert guards._host_ipv6_addresses(tmp_path / "absent") == []
    f = tmp_path / "if_inet6"
    f.write_text(
        "zz" * 16 + " 02 40 00 80 eth0\n"  # 32 characters, not hex
        "short 02 40 00 80 eth0\n"
        "00000000000000000000000000000001 01 80 10 80 lo\n"
        "20010db8000000000000000000000042 02 40 00 00 eth0\n"
    )
    assert guards._host_ipv6_addresses(f) == ["2001:0db8:0000:0000:0000:0000:0000:0042", "2001:db8::42"]


def test_redactor_username_fallback_when_passwd_has_no_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    import pwd

    def missing(_uid: int) -> Any:
        raise KeyError("uid not in passwd")

    monkeypatch.setattr(pwd, "getpwuid", missing)
    monkeypatch.setenv("USER", "labstudent")
    r = guards.Redactor(hostname="box", home="/h", ipv4=[], ipv6=[])
    assert r.username == "labstudent" and r("labstudent@box") == "<user>@<host>"


@pytest.mark.parametrize(
    ("kwargs", "text", "expected"),
    [
        ({"home": "/"}, "/etc/passwd", "/etc/passwd"),  # a home of "/" would erase every path
        ({"home": ""}, "/srv/x", "/srv/x"),
        ({"hostname": "a"}, "a cat", "a cat"),  # one-letter names are not redacted
        ({"username": "root"}, "root owns /", "root owns /"),
        ({"username": "x"}, "x y", "x y"),
    ],
)
def test_redactor_never_mangles_text_for_degenerate_identities(
    kwargs: dict[str, str], text: str, expected: str
) -> None:
    base: dict[str, Any] = {"hostname": "hostzz", "username": "userzz", "home": "/home/userzz", "ipv4": [], "ipv6": []}
    assert guards.Redactor(**(base | kwargs))(text) == expected
