"""Owned-workspace file operations (EXP-009 file permissions; side-effect class ``workspace``).

Every operation acts on a single plain file name inside this run's workspace
(``$XDG_STATE_HOME/linuxforge/work/<run-id>/``). Names cannot contain separators, files are
never followed through symlinks, only files created by this run can be changed or removed, and
modes are restricted to permission bits (no setuid/setgid/sticky).
"""

from __future__ import annotations

import os
import stat
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, StringConstraints

from linuxforge.core.context import OpContext
from linuxforge.core.registry import OperationRegistry

PlainName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")]
# Permission bits only, written as a quoted octal string such as "0640" (YAML 1.1 would otherwise
# turn an unquoted 0640 into the decimal integer 416).
ModeString = Annotated[str, StringConstraints(pattern=r"^0?[0-7]{3}$")]
PROBE_CONTENT = b"LinuxForge EXP-009 permission probe\n"


class NameParams(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    name: PlainName


class NameModeParams(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    name: PlainName
    mode: ModeString


def _mode(text: str) -> int:
    value = int(text, 8)
    if value & ~0o777:  # unreachable given the pattern; kept as a fail-closed guard
        raise ValueError("only permission bits are allowed")
    return value


def _fmt(mode: int) -> str:
    return f"{stat.S_IMODE(mode):04o}"


def register(reg: OperationRegistry) -> None:
    common: dict[str, Any] = {
        "backends": {"native"},
        "side_effect": "workspace",
        "requires": {"non_root"},
        "default_timeout": 5.0,
        "max_timeout": 30.0,
    }

    @reg.operation(
        "ws_create_file",
        description="Create a small probe file in the owned workspace with an exact mode",
        params=NameModeParams,
        outputs={"name": str, "mode": str, "size": int},
        **common,
    )
    def ws_create_file(ctx: OpContext, p: NameModeParams) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws.write_file(p.name, PROBE_CONTENT, mode=0o600)
        ws.chmod(p.name, _mode(p.mode))  # exact mode regardless of the process umask
        st = ws.stat_entry(p.name)
        return {"name": p.name, "mode": _fmt(st.st_mode), "size": st.st_size}

    @reg.operation(
        "ws_chmod",
        description="Change the permission bits of a file this run created",
        params=NameModeParams,
        outputs={"name": str, "before": str, "after": str},
        **common,
    )
    def ws_chmod(ctx: OpContext, p: NameModeParams) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        before = _fmt(ws.stat_entry(p.name).st_mode)
        ws.chmod(p.name, _mode(p.mode))
        return {"name": p.name, "before": before, "after": _fmt(ws.stat_entry(p.name).st_mode)}

    @reg.operation(
        "ws_stat",
        description="Report type, permission bits and ownership of a workspace entry",
        params=NameParams,
        outputs={"name": str, "mode": str, "symbolic": str, "is_regular": bool, "owned_by_me": bool},
        probe=True,
        **common,
    )
    def ws_stat(ctx: OpContext, p: NameParams) -> dict[str, Any]:
        st = ctx.ensure_workspace().stat_entry(p.name)
        return {
            "name": p.name,
            "mode": _fmt(st.st_mode),
            "symbolic": stat.filemode(st.st_mode),
            "is_regular": stat.S_ISREG(st.st_mode),
            "owned_by_me": st.st_uid == os.geteuid(),
        }

    @reg.operation(
        "ws_probe_access",
        description="Ask the kernel whether this unprivileged process may open the file for read/write",
        params=NameParams,
        outputs={"name": str, "readable": bool, "writable": bool},
        probe=True,
        **common,
    )
    def ws_probe_access(ctx: OpContext, p: NameParams) -> dict[str, Any]:
        readable, writable = ctx.ensure_workspace().probe_access(p.name)
        return {"name": p.name, "readable": readable, "writable": writable}

    @reg.operation(
        "ws_remove",
        description="Remove a file this run created (cleanup)",
        params=NameParams,
        outputs={"name": str, "removed": bool},
        **common,
    )
    def ws_remove(ctx: OpContext, p: NameParams) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws.remove(p.name)
        return {"name": p.name, "removed": True}
