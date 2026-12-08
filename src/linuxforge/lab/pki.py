"""Per-lab credentials, generated at ``lab up`` with host ``openssl`` and ``ssh-keygen`` (argv fixed here).

* a lab CA (EC P-256, 7 days) - the *only* trust anchor LinuxForge uses for lab HTTPS (SAFE-14);
* a server certificate for ``web.lab.linuxforge.test`` (+ www, localhost, 127.0.0.1) signed by it;
* an SSH host key and a client key (ed25519, no passphrase, lab-only) and a strict known_hosts;
* a random DB application password.

Everything lives in the lab state directory (mode 0700, files 0600 except public material) and is
deleted by ``lab down``. Private keys and the password are never written to evidence.
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from linuxforge.core.errors import OperationError
from linuxforge.core.executor import BoundedExecutor

LAB_DOMAIN = "lab.linuxforge.test"
WEB_NAME = f"web.{LAB_DOMAIN}"
SAN = f"subjectAltName=DNS:{WEB_NAME},DNS:www.{LAB_DOMAIN},DNS:localhost,IP:127.0.0.1"
SECRET_FILES = ("ca.key", "server.key", "ssh_host_ed25519_key", "lab_client_ed25519", "db_app_password")


@dataclass(frozen=True)
class LabPki:
    root: Path

    def path(self, name: str) -> Path:
        return self.root / name


def _run(ex: BoundedExecutor, argv: list[str], what: str) -> None:
    res = ex.run(argv, timeout=60)
    if not res.ok:
        msg = (res.text("stderr").strip().splitlines() or [f"exit {res.returncode}"])[-1][:200]
        raise OperationError(f"{what} failed: {msg}")


def generate(root: Path, lab_id: str, ex: BoundedExecutor | None = None) -> LabPki:
    ex = ex or BoundedExecutor()
    p = LabPki(root)
    ec = ["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes"]
    _run(
        ex,
        ["openssl", "req", "-x509", *ec, "-keyout", str(p.path("ca.key")), "-out", str(p.path("ca.crt")),
         "-days", "7", "-subj", f"/O=LinuxForge/CN=LinuxForge Lab CA {lab_id}",
         "-addext", "basicConstraints=critical,CA:TRUE,pathlen:0",
         "-addext", "keyUsage=critical,keyCertSign,cRLSign"],
        "lab CA generation",
    )  # fmt: skip
    _run(
        ex,
        ["openssl", "req", "-new", *ec, "-keyout", str(p.path("server.key")), "-out", str(p.path("server.csr")),
         "-subj", f"/O=LinuxForge/CN={WEB_NAME}"],
        "server key generation",
    )  # fmt: skip
    p.path("server.ext").write_text(
        f"{SAN}\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n"
    )
    _run(
        ex,
        ["openssl", "x509", "-req", "-in", str(p.path("server.csr")), "-CA", str(p.path("ca.crt")),
         "-CAkey", str(p.path("ca.key")), "-set_serial", str(secrets.randbits(63)), "-days", "7",
         "-extfile", str(p.path("server.ext")), "-out", str(p.path("server.crt"))],
        "server certificate signing",
    )  # fmt: skip
    for key, comment in (("ssh_host_ed25519_key", "linuxforge-lab-host"), ("lab_client_ed25519", "linuxforge-lab")):
        _run(
            ex,
            ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", comment, "-f", str(p.path(key))],
            f"{key} generation",
        )
    p.path("db_app_password").write_text(secrets.token_hex(24))
    p.path("authorized_key").write_text(p.path("lab_client_ed25519.pub").read_text())
    for name in os.listdir(root):
        os.chmod(root / name, 0o600 if name in SECRET_FILES else 0o644)
    return p


def write_known_hosts(p: LabPki, ssh_port: int) -> Path:
    """known_hosts pinning the lab's host key to [127.0.0.1]:<port> (StrictHostKeyChecking=yes)."""
    key_type, key_b64 = p.path("ssh_host_ed25519_key.pub").read_text().split()[:2]
    kh = p.path("known_hosts")
    kh.write_text(f"[127.0.0.1]:{ssh_port} {key_type} {key_b64}\n")
    kh.chmod(0o644)
    return kh
