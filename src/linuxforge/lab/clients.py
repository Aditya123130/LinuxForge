"""Host-side lab clients: HTTP(S) with strict verification and key-only SSH (no user configuration).

HTTPS trusts *only* the lab CA, checks the host name ``web.lab.linuxforge.test`` and connects to the
127.0.0.1-bound port; verification is never disabled (SAFE-14, SVC-10). SSH runs the system client
with ``-F /dev/null`` (no user ssh_config, so no ProxyCommand or other user settings), BatchMode, the
lab key only, no agent, and a strict known_hosts pinning the lab host key.
"""

from __future__ import annotations

import http.client
import socket
import ssl
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from linuxforge.core.executor import BoundedExecutor, ExecResult
from linuxforge.lab.pki import WEB_NAME

MAX_BODY = 256 * 1024
SshCommand = Literal["whoami", "hostname", "uname", "id", "os_release"]
SSH_COMMANDS: dict[str, str] = {  # remote command strings are constants; YAML picks a key
    "whoami": "whoami",
    "hostname": "hostname",
    "uname": "uname -s",
    "id": "id -un",
    "os_release": "cat /etc/os-release",
}


@dataclass
class HttpResult:
    status: int
    content_type: str
    body: str
    truncated: bool
    tls_version: str = ""
    cert_subject_cn: str = ""
    cert_issuer_cn: str = ""
    cert_san: tuple[str, ...] = ()


def _cn(name: Any) -> str:
    """commonName from a ``getpeercert()`` subject/issuer (a tuple of RDN tuples of (key, value))."""
    for rdn in name or ():
        for k, v in rdn:
            if k == "commonName":
                return str(v)
    return ""


def _read(resp: http.client.HTTPResponse) -> tuple[str, bool]:
    data = resp.read(MAX_BODY + 1)
    return data[:MAX_BODY].decode("utf-8", errors="replace"), len(data) > MAX_BODY


def lab_tls_context(ca_file: Path) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)  # no default trust store: the lab CA is the only anchor
    ctx.load_verify_locations(cafile=str(ca_file))
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def https_request(
    port: int,
    ca_file: Path,
    path: str,
    *,
    method: str = "GET",
    body: str | None = None,
    timeout: float = 10.0,
    context: ssl.SSLContext | None = None,
) -> HttpResult:
    """Request ``path`` from the lab web server over HTTPS, verifying the certificate against the lab CA."""
    ctx = context or lab_tls_context(ca_file)
    raw = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    try:
        tls = ctx.wrap_socket(raw, server_hostname=WEB_NAME)
    except BaseException:
        raw.close()
        raise
    try:
        cert = tls.getpeercert() or {}
        tls_version = tls.version() or ""  # read now: http.client may close the socket after the response
        conn = http.client.HTTPConnection(WEB_NAME, port, timeout=timeout)
        conn.sock = tls  # already connected and verified
        headers = {"Host": WEB_NAME}
        if body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        text, truncated = _read(resp)
        san_raw: Any = cert.get("subjectAltName", ())
        san = tuple(f"{k}:{v}" for k, v in san_raw)
        return HttpResult(
            status=resp.status,
            content_type=resp.getheader("Content-Type", "") or "",
            body=text,
            truncated=truncated,
            tls_version=tls_version,
            cert_subject_cn=_cn(cert.get("subject", ())),
            cert_issuer_cn=_cn(cert.get("issuer", ())),
            cert_san=san,
        )
    finally:
        tls.close()


def http_request(port: int, path: str, timeout: float = 10.0) -> HttpResult:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request("GET", path, headers={"Host": WEB_NAME})
        resp = conn.getresponse()
        text, truncated = _read(resp)
        return HttpResult(resp.status, resp.getheader("Content-Type", "") or "", text, truncated)
    finally:
        conn.close()


def ssh_argv(port: int, key: Path, known_hosts: Path, remote: str, *, auth: str = "publickey") -> list[str]:
    """The complete ssh argv; nothing comes from the user's ssh configuration or agent."""
    return [
        "ssh", "-F", "/dev/null", "-p", str(port), "-i", str(key),
        "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "IdentityAgent=none",
        "-o", f"UserKnownHostsFile={known_hosts}", "-o", "GlobalKnownHostsFile=/dev/null",
        "-o", "StrictHostKeyChecking=yes", "-o", "UpdateHostKeys=no", "-o", "ConnectTimeout=10",
        "-o", f"PreferredAuthentications={auth}", "-o", "ForwardAgent=no", "-o", "ForwardX11=no",
        "-o", "ClearAllForwardings=yes", "-o", "LogLevel=ERROR",
        "lflab@127.0.0.1", remote,
    ]  # fmt: skip


def ssh_run(
    ex: BoundedExecutor,
    port: int,
    key: Path,
    known_hosts: Path,
    command: str,
    *,
    auth: str = "publickey",
    timeout: float = 20.0,
) -> ExecResult:
    if command not in SSH_COMMANDS:
        raise ValueError(f"unknown lab ssh command {command!r}")
    if auth not in ("publickey", "password"):
        raise ValueError("auth must be publickey or password")
    return ex.run(ssh_argv(port, key, known_hosts, SSH_COMMANDS[command], auth=auth), timeout=min(timeout, 20.0))
