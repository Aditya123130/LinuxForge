"""System-identity operations (EXP-001, EXP-002). Read-only; no shell; fixed paths and argv."""

from __future__ import annotations

import os
import re
import stat
from typing import Any

from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError
from linuxforge.core.registry import NoParams, OperationRegistry

MAX_OS_RELEASE_BYTES = 64 * 1024
OS_RELEASE_PATHS = ("/etc/os-release", "/usr/lib/os-release")  # os-release(5) lookup order
_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_UNQUOTED_OK = re.compile(r"^[^\s\"'`$\\]*$")


def _unquote(raw: str) -> str | None:
    """Decode one os-release value per os-release(5); ``None`` means malformed.

    Values are *parsed*, never executed: no variable expansion or command substitution happens.
    """
    if not raw:
        return ""
    q = raw[0]
    if q in ("'", '"'):
        if len(raw) < 2 or raw[-1] != q:
            return None
        body = raw[1:-1]
        if q == "'":
            return None if "'" in body else body
        out: list[str] = []
        i = 0
        while i < len(body):
            ch = body[i]
            if ch == "\\":
                if i + 1 >= len(body):
                    return None
                nxt = body[i + 1]
                # only these characters may be escaped inside double quotes
                out.append(nxt if nxt in '"\\`$' else "\\" + nxt)
                i += 2
                continue
            if ch == '"':
                return None  # unescaped quote inside the value
            out.append(ch)
            i += 1
        return "".join(out)
    return raw if _UNQUOTED_OK.match(raw) else None


def parse_os_release(text: str) -> tuple[dict[str, str], list[int]]:
    """Return (fields, malformed line numbers). Later assignments override earlier ones."""
    fields: dict[str, str] = {}
    malformed: list[int] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        key, sep, raw = s.partition("=")
        if not sep or not _KEY_RE.match(key):
            malformed.append(lineno)
            continue
        value = _unquote(raw)
        if value is None:
            malformed.append(lineno)
            continue
        fields[key] = value
    return fields, malformed


def register(reg: OperationRegistry) -> None:
    @reg.operation(
        "read_os_release",
        description="Parse os-release(5) (/etc/os-release, then /usr/lib/os-release) without executing it",
        backends={"native"},
        side_effect="read_only",
        outputs={
            "source": str,
            "id": str,
            "id_defaulted": bool,
            "name": str,
            "pretty_name": str,
            "version_id": (str, type(None)),
            "id_like": list,
            "field_count": int,
            "malformed_lines": int,
        },
        requires={"os_release"},
        default_timeout=5.0,
        max_timeout=30.0,
    )
    def read_os_release(ctx: OpContext, params: NoParams) -> dict[str, Any]:
        problems: list[str] = []
        for candidate in OS_RELEASE_PATHS:
            ctx.remaining()
            path = ctx.host_path(candidate)
            try:
                # /etc/os-release is normally a symlink to ../usr/lib/os-release; following it is
                # intended. The opened object must be a regular file and is read with a size cap.
                fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK)
            except FileNotFoundError:
                problems.append(f"{candidate}: not found")
                continue
            except PermissionError:
                problems.append(f"{candidate}: permission denied")
                continue
            except OSError as exc:
                problems.append(f"{candidate}: {exc.strerror}")
                continue
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    problems.append(f"{candidate}: not a regular file")
                    continue
                data = os.read(fd, MAX_OS_RELEASE_BYTES + 1)
            except OSError as exc:
                problems.append(f"{candidate}: unreadable ({exc.strerror})")
                continue
            finally:
                os.close(fd)
            if len(data) > MAX_OS_RELEASE_BYTES:
                raise OperationError(f"{candidate} exceeds {MAX_OS_RELEASE_BYTES} bytes; refusing to parse")
            fields, malformed = parse_os_release(data.decode("utf-8", errors="replace"))
            os_id = fields.get("ID", "")
            name = fields.get("NAME") or "Linux"  # defaults from os-release(5)
            return {
                "source": candidate,
                "id": os_id or "linux",
                "id_defaulted": not os_id,
                "name": name,
                "pretty_name": fields.get("PRETTY_NAME") or "Linux",
                "version_id": fields.get("VERSION_ID"),
                "id_like": fields.get("ID_LIKE", "").split(),
                "field_count": len(fields),
                "malformed_lines": len(malformed),
            }
        raise OperationError("no readable os-release file: " + "; ".join(problems))

    @reg.operation(
        "read_kernel_identity",
        description="Kernel name, release, version and machine from uname(2) and /proc/sys/kernel",
        backends={"native"},
        side_effect="read_only",
        outputs={
            "sysname": str,
            "release": str,
            "version": str,
            "machine": str,
            "proc_osrelease": (str, type(None)),
            "proc_ostype": (str, type(None)),
            "pointer_bits": int,
        },
        requires={"linux"},
        default_timeout=5.0,
        max_timeout=30.0,
    )
    def read_kernel_identity(ctx: OpContext, params: NoParams) -> dict[str, Any]:
        u = os.uname()

        def proc(name: str) -> str | None:
            try:
                with open(ctx.host_path(f"/proc/sys/kernel/{name}"), "rb") as fh:
                    return fh.read(256).decode("utf-8", "replace").strip() or None
            except OSError:
                return None

        import struct

        return {
            "sysname": u.sysname,
            "release": u.release,
            "version": u.version,
            "machine": u.machine,
            "proc_osrelease": proc("osrelease"),
            "proc_ostype": proc("ostype"),
            "pointer_bits": struct.calcsize("P") * 8,
        }

    @reg.operation(
        "run_uname",
        description="Run the uname binary with fixed argv (-s -r -m) and parse its three fields",
        backends={"native"},
        side_effect="read_only",
        outputs={"sysname": str, "release": str, "machine": str, "exit_code": int},
        requires={"uname_binary"},
        default_timeout=5.0,
        max_timeout=30.0,
    )
    def run_uname(ctx: OpContext, params: NoParams) -> dict[str, Any]:
        res = ctx.run(["uname", "-s", "-r", "-m"])
        if res.output_limit_exceeded:
            raise OperationError("uname output exceeded the output cap")
        if res.returncode != 0:
            raise OperationError(f"uname exited with status {res.returncode}")
        parts = res.text().split()
        if len(parts) != 3:
            raise OperationError(f"unexpected uname output: {len(parts)} fields instead of 3")
        return {"sysname": parts[0], "release": parts[1], "machine": parts[2], "exit_code": res.returncode}
