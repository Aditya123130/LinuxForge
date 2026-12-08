"""Safety guards shared by all layers (SAFE-01, SAFE-04, SAFE-09, SAFE-11; NEG-06, NEG-08, NEG-10).

LinuxForge is educational software, not a hardened sandbox (SAFE-10). These guards make the
documented boundaries explicit and testable; they do not claim to stop a malicious local user.
"""

from __future__ import annotations

import os
import re
import socket
from collections.abc import Iterable
from pathlib import Path

from linuxforge.core.errors import SafetyViolation

# Host block devices and Windows mounts that no LinuxForge operation may target (SAFE-11).
_DEVICE_PATTERNS = (
    re.compile(r"^/dev/(sd[a-z]+|hd[a-z]+|vd[a-z]+|xvd[a-z]+|nvme\d+(n\d+(p\d+)?)?|mmcblk\d+(p\d+)?)\d*$"),
    re.compile(r"^/dev/(mapper|md|dm-|loop|disk|block)(/|\d|$)"),
    re.compile(r"^/mnt/[a-z](/|$)"),  # WSL drvfs mounts of Windows drives
)


def is_dangerous_target(path: str) -> bool:
    """True for physical/virtual block devices, device-mapper nodes and Windows drive mounts."""
    normalized = os.path.normpath(path) if path else path
    return any(p.match(normalized) for p in _DEVICE_PATTERNS)


def reject_dangerous_target(path: str) -> None:
    if is_dangerous_target(path):
        raise SafetyViolation(f"refusing to target protected host device or mount: {path!r}")


def running_as_root() -> bool:
    return os.geteuid() == 0


def require_unprivileged() -> None:
    """The CLI must run unprivileged (SAFE-01); refuse root instead of silently continuing."""
    if running_as_root():
        raise SafetyViolation("LinuxForge must not run as root; run it as an unprivileged user")


def validate_plain_name(name: str, what: str = "name") -> str:
    """A single path component: no separators, no traversal, no NUL, bounded length."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", name or "") or name in (".", ".."):
        raise SafetyViolation(f"invalid {what} {name!r}: must be a plain name without path separators")
    return name


# ---------------------------------------------------------------------------- redaction
_MAC_RE = re.compile(r"\b[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}\b")
_LINK_LOCAL_RE = re.compile(r"\bfe80::[0-9a-fA-F:]*", re.IGNORECASE)


def _host_ipv4_addresses() -> list[str]:
    addrs: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            addrs.add(str(info[4][0]))
    except OSError:
        pass
    try:  # interfaces' addresses from the routing table view, read-only
        for line in Path("/proc/net/fib_trie").read_text().splitlines():
            line = line.strip()
            if line.startswith("|-- "):
                addrs.add(line[4:])
    except OSError:
        pass
    return sorted(a for a in addrs if not a.startswith(("127.", "0.", "255.")) and not a.endswith((".0", ".255")))


def _host_ipv6_addresses(path: Path = Path("/proc/net/if_inet6")) -> list[str]:
    """This host's non-loopback IPv6 addresses (link-local ones are also removed by pattern), both spellings."""
    import ipaddress

    out: set[str] = set()
    try:
        rows = path.read_text().splitlines()
    except OSError:
        return []
    for row in rows:
        cols = row.split()
        if len(cols) != 6 or len(cols[0]) != 32:
            continue
        try:
            addr = ipaddress.IPv6Address(int(cols[0], 16))
        except ValueError:
            continue
        if addr.is_loopback or addr.is_unspecified:
            continue
        out.update((addr.compressed, addr.exploded))
    return sorted(out, key=len, reverse=True)  # longest first: never leave a partial match behind


class Redactor:
    """Replaces host identifiers with stable placeholders (ADR-12)."""

    def __init__(
        self,
        hostname: str | None = None,
        username: str | None = None,
        home: str | None = None,
        ipv4: Iterable[str] | None = None,
        ipv6: Iterable[str] | None = None,
        extra_secrets: Iterable[str] = (),
    ) -> None:
        self.hostname = hostname if hostname is not None else socket.gethostname()
        if username is None:
            try:
                import pwd

                username = pwd.getpwuid(os.getuid()).pw_name
            except (KeyError, ImportError):
                username = os.environ.get("USER", "")
        self.username = username
        self.home = home if home is not None else str(Path.home())
        self.ipv4 = list(ipv4) if ipv4 is not None else _host_ipv4_addresses()
        self.ipv6 = list(ipv6) if ipv6 is not None else _host_ipv6_addresses()
        self.secrets = [s for s in extra_secrets if s]

    def __call__(self, text: str) -> str:
        for secret in self.secrets:
            text = text.replace(secret, "<redacted-secret>")
        if self.home and self.home not in ("/", ""):
            text = text.replace(self.home, "<home>")
        if self.hostname and len(self.hostname) >= 2:
            text = re.sub(re.escape(self.hostname), "<host>", text, flags=re.IGNORECASE)
        if self.username and len(self.username) >= 2 and self.username != "root":
            text = re.sub(rf"\b{re.escape(self.username)}\b", "<user>", text)
        for ip in self.ipv4:
            text = re.sub(rf"(?<![\d.]){re.escape(ip)}(?![\d])", "<host-ipv4>", text)
        for ip6 in self.ipv6:
            text = re.sub(rf"(?<![0-9A-Fa-f:]){re.escape(ip6)}(?![0-9A-Fa-f:])", "<host-ipv6>", text, flags=re.I)
        text = _LINK_LOCAL_RE.sub("fe80::<redacted>", text)
        return _MAC_RE.sub("<mac>", text)
