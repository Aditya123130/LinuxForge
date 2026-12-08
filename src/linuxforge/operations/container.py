"""Lab-container operations (class B: SEC-001...004, FS-006, FS-008, FS-009; EXP-011...014).

Everything here runs inside *this run's* disposable lab container (``LabSession``): no network,
rootless Docker, a fixed capability profile, memory/pids limits, no host mounts, removed and
verified gone during cleanup. Host accounts, groups and files are never touched.

Argv is built in code from typed parameters (names match ``USER_RE``; paths are relative to
``/lab``). The one shell snippet (umask) is a constant; its inputs are passed as positional
arguments, never interpolated. ``su`` runs a constant ``id`` command string.
"""

from __future__ import annotations

import secrets
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError
from linuxforge.core.registry import OperationRegistry
from linuxforge.operations.files import RelPath

AccountName = Annotated[str, StringConstraints(pattern=r"^lf[a-z0-9_]{1,14}$")]  # lab accounts only
ModeStr = Annotated[str, StringConstraints(pattern=r"^0?[0-7]{3}$")]
Perms = Literal["---", "r--", "rw-", "r-x", "rwx"]
LAB = "/lab"


class _P(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class GroupP(_P):
    group: AccountName


class UserAddP(_P):
    user: AccountName
    primary_group: AccountName | None = None
    groups: list[AccountName] = Field(default_factory=list, max_length=4)
    shell: Literal["/bin/bash", "/bin/sh", "/sbin/nologin"] = "/bin/bash"
    comment: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9 ._-]{0,40}$")] = ""


class UserP(_P):
    user: AccountName


class UserModP(_P):
    user: AccountName
    add_groups: list[AccountName] = Field(default_factory=list, max_length=4)
    shell: Literal["/bin/bash", "/bin/sh", "/sbin/nologin"] | None = None
    comment: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9 ._-]{0,40}$")] | None = None


class LockP(_P):
    user: AccountName
    action: Literal["lock", "unlock"]


class UserDelP(_P):
    user: AccountName
    remove_home: bool = True


class FileP(_P):
    path: RelPath
    mode: ModeStr = "0644"
    kind: Literal["file", "dir"] = "file"


class PathP(_P):
    path: RelPath


class ChownP(_P):
    path: RelPath
    user: AccountName | Literal["root"]
    group: AccountName | Literal["root"]


class AccessP(_P):
    path: RelPath
    user: AccountName


class AclP(_P):
    path: RelPath
    user: AccountName
    perms: Perms


class SuP(_P):
    user: AccountName
    as_user: AccountName | None = None  # who attempts the switch; None = root


class UmaskP(_P):
    umask: Annotated[str, StringConstraints(pattern=r"^0?[0-7]{3}$")]
    path: RelPath
    kind: Literal["file", "dir"] = "file"


def _lab(path: str) -> str:
    return f"{LAB}/{path}"


def _ok(res: Any, what: str) -> str:
    if not res.ok:
        msg = (res.text("stderr").strip().splitlines() or [f"exit {res.returncode}"])[-1][:200]
        raise OperationError(f"{what} failed in the lab container: {msg}")
    return str(res.text())


def _x(ctx: OpContext, argv: list[str], what: str, *, user: str | None = None, stdin: bytes | None = None) -> str:
    res = ctx.lab().exec(argv, user=user, stdin=stdin, timeout=min(30.0, ctx.remaining()))
    ctx.exec_log.append(res)
    return _ok(res, what)


def _user_info(ctx: OpContext, user: str) -> dict[str, Any]:
    res = ctx.lab().exec(["getent", "passwd", user], timeout=min(15.0, ctx.remaining()))
    ctx.exec_log.append(res)
    if res.returncode == 2:  # not found
        return {
            "user": user,
            "exists": False,
            "uid": -1,
            "gid": -1,
            "home": "",
            "shell": "",
            "comment": "",
            "groups": [],
            "password_status": "",
            "home_exists": False,
        }
    fields = _ok(res, "getent").strip().split(":")
    groups = _x(ctx, ["id", "-nG", user], "id").split()
    status = _x(ctx, ["passwd", "--status", user], "passwd --status").split()
    home_res = ctx.lab().exec(["test", "-d", fields[5]], timeout=min(10.0, ctx.remaining()))
    return {
        "user": user,
        "exists": True,
        "uid": int(fields[2]),
        "gid": int(fields[3]),
        "home": fields[5],
        "shell": fields[6],
        "comment": fields[4],
        "groups": sorted(groups),
        "password_status": status[1] if len(status) > 1 else "",  # P = usable, L = locked, NP = none
        "home_exists": home_res.returncode == 0,
    }


USER_OUT = {
    "user": str,
    "exists": bool,
    "uid": int,
    "gid": int,
    "home": str,
    "shell": str,
    "comment": str,
    "groups": list,
    "password_status": str,
    "home_exists": bool,
}


def register(reg: OperationRegistry) -> None:
    common: dict[str, Any] = {
        "backends": {"docker"},
        "side_effect": "lab",
        "requires": {"docker_rootless", "docker_lab_image"},
        "default_timeout": 60.0,  # the first call also starts the lab container
        "max_timeout": 120.0,
    }

    @reg.operation(
        "ctr_group_add",
        description="groupadd in the lab container",
        params=GroupP,
        outputs={"group": str, "gid": int},
        **common,
    )
    def ctr_group_add(ctx: OpContext, p: GroupP) -> dict[str, Any]:
        _x(ctx, ["groupadd", p.group], "groupadd")
        gid = _x(ctx, ["getent", "group", p.group], "getent group").split(":")[2]
        return {"group": p.group, "gid": int(gid)}

    @reg.operation(
        "ctr_group_del",
        description="groupdel in the lab container",
        params=GroupP,
        outputs={"group": str, "exists": bool},
        **common,
    )
    def ctr_group_del(ctx: OpContext, p: GroupP) -> dict[str, Any]:
        _x(ctx, ["groupdel", p.group], "groupdel")
        res = ctx.lab().exec(["getent", "group", p.group], timeout=min(10.0, ctx.remaining()))
        return {"group": p.group, "exists": res.returncode == 0}

    @reg.operation(
        "ctr_user_add",
        description="useradd (with home directory) in the lab container",
        params=UserAddP,
        outputs=USER_OUT,
        **common,
    )
    def ctr_user_add(ctx: OpContext, p: UserAddP) -> dict[str, Any]:
        argv = ["useradd", "--create-home", "--shell", p.shell]
        if p.primary_group:
            argv += ["--gid", p.primary_group]
        if p.groups:
            argv += ["--groups", ",".join(p.groups)]
        if p.comment:
            argv += ["--comment", p.comment]
        _x(ctx, [*argv, p.user], "useradd")
        return _user_info(ctx, p.user)

    @reg.operation(
        "ctr_user_password",
        description="Set a random, never-recorded lab password (chpasswd via stdin)",
        params=UserP,
        outputs={"user": str, "password_set": bool, "password_status": str},
        **common,
    )
    def ctr_user_password(ctx: OpContext, p: UserP) -> dict[str, Any]:
        secret = secrets.token_urlsafe(18)  # disposable; exists only in the container's /etc/shadow
        _x(ctx, ["chpasswd"], "chpasswd", stdin=f"{p.user}:{secret}\n".encode())
        info = _user_info(ctx, p.user)
        return {
            "user": p.user,
            "password_set": info["password_status"] == "P",  # noqa: S105 - passwd status letter, not a secret
            "password_status": info["password_status"],
        }

    @reg.operation(
        "ctr_user_info",
        description="passwd entry, groups and password status of a lab account",
        params=UserP,
        outputs=USER_OUT,
        **common,
    )
    def ctr_user_info(ctx: OpContext, p: UserP) -> dict[str, Any]:
        return _user_info(ctx, p.user)

    @reg.operation(
        "ctr_user_mod",
        description="usermod (supplementary groups, shell, comment) in the lab container",
        params=UserModP,
        outputs=USER_OUT,
        **common,
    )
    def ctr_user_mod(ctx: OpContext, p: UserModP) -> dict[str, Any]:
        argv = ["usermod"]
        if p.add_groups:
            argv += ["--append", "--groups", ",".join(p.add_groups)]
        if p.shell:
            argv += ["--shell", p.shell]
        if p.comment is not None:
            argv += ["--comment", p.comment]
        if len(argv) == 1:
            raise OperationError("ctr_user_mod needs at least one change")
        _x(ctx, [*argv, p.user], "usermod")
        return _user_info(ctx, p.user)

    @reg.operation(
        "ctr_user_lock",
        description="Lock or unlock a lab account's password (usermod -L/-U)",
        params=LockP,
        outputs={"user": str, "action": str, "password_status": str, "shadow_marked": bool},
        **common,
    )
    def ctr_user_lock(ctx: OpContext, p: LockP) -> dict[str, Any]:
        _x(ctx, ["usermod", "--lock" if p.action == "lock" else "--unlock", p.user], f"usermod {p.action}")
        shadow = _x(ctx, ["getent", "shadow", p.user], "getent shadow").split(":")
        return {
            "user": p.user,
            "action": p.action,
            "password_status": _user_info(ctx, p.user)["password_status"],
            "shadow_marked": len(shadow) > 1 and shadow[1].startswith("!"),
        }

    @reg.operation(
        "ctr_user_del",
        description="userdel (optionally removing the home directory)",
        params=UserDelP,
        outputs={"user": str, "exists": bool, "home_exists": bool},
        **common,
    )
    def ctr_user_del(ctx: OpContext, p: UserDelP) -> dict[str, Any]:
        home = _user_info(ctx, p.user)["home"]
        _x(ctx, ["userdel", *(["--remove"] if p.remove_home else []), p.user], "userdel")
        info = _user_info(ctx, p.user)
        res = ctx.lab().exec(["test", "-e", home or "/nonexistent"], timeout=min(10.0, ctx.remaining()))
        return {"user": p.user, "exists": info["exists"], "home_exists": res.returncode == 0}

    @reg.operation(
        "ctr_create",
        description="Create a file or directory under /lab with an exact mode",
        params=FileP,
        outputs={"path": str, "mode": str, "owner": str, "group": str},
        **common,
    )
    def ctr_create(ctx: OpContext, p: FileP) -> dict[str, Any]:
        target = _lab(p.path)
        if p.kind == "dir":
            _x(ctx, ["mkdir", "--mode", p.mode, "--", target], "mkdir")
        else:
            _x(ctx, ["install", "--mode", p.mode, "/dev/null", target], "install")
        out = _x(ctx, ["stat", "-c", "%a|%U|%G", "--", target], "stat").strip().split("|")
        return {"path": p.path, "mode": out[0].zfill(4), "owner": out[1], "group": out[2]}

    @reg.operation(
        "ctr_chown",
        description="chown user:group of a /lab entry (root inside the container)",
        params=ChownP,
        outputs={"path": str, "owner": str, "group": str},
        **common,
    )
    def ctr_chown(ctx: OpContext, p: ChownP) -> dict[str, Any]:
        _x(ctx, ["chown", f"{p.user}:{p.group}", "--", _lab(p.path)], "chown")
        out = _x(ctx, ["stat", "-c", "%U|%G", "--", _lab(p.path)], "stat").strip().split("|")
        return {"path": p.path, "owner": out[0], "group": out[1]}

    @reg.operation(
        "ctr_stat",
        description="Owner, group, mode and type of a /lab entry",
        params=PathP,
        outputs={"path": str, "owner": str, "group": str, "mode": str, "type": str},
        **common,
    )
    def ctr_stat(ctx: OpContext, p: PathP) -> dict[str, Any]:
        out = _x(ctx, ["stat", "-c", "%U|%G|%a|%F", "--", _lab(p.path)], "stat").strip().split("|")
        return {"path": p.path, "owner": out[0], "group": out[1], "mode": out[2].zfill(4), "type": out[3]}

    @reg.operation(
        "ctr_access",
        description="Can a lab account read/write a /lab entry? (`test -r/-w` as that user)",
        params=AccessP,
        outputs={"path": str, "user": str, "readable": bool, "writable": bool},
        **common,
    )
    def ctr_access(ctx: OpContext, p: AccessP) -> dict[str, Any]:
        result = {}
        for flag in ("-r", "-w"):
            res = ctx.lab().exec(["test", flag, _lab(p.path)], user=p.user, timeout=min(10.0, ctx.remaining()))
            ctx.exec_log.append(res)
            if res.returncode not in (0, 1):
                raise OperationError(f"test {flag} as {p.user} failed with exit {res.returncode}")
            result[flag] = res.returncode == 0
        return {"path": p.path, "user": p.user, "readable": result["-r"], "writable": result["-w"]}

    @reg.operation(
        "ctr_setfacl",
        description="Grant a lab account POSIX ACL permissions on a /lab entry",
        params=AclP,
        outputs={"path": str, "entries": list, "mask": str},
        **common,
    )
    def ctr_setfacl(ctx: OpContext, p: AclP) -> dict[str, Any]:
        _x(ctx, ["setfacl", "--modify", f"u:{p.user}:{p.perms}", "--", _lab(p.path)], "setfacl")
        return _getfacl(ctx, p.path)

    @reg.operation(
        "ctr_getfacl",
        description="POSIX ACL entries of a /lab entry",
        params=PathP,
        outputs={"path": str, "entries": list, "mask": str},
        **common,
    )
    def ctr_getfacl(ctx: OpContext, p: PathP) -> dict[str, Any]:
        return _getfacl(ctx, p.path)

    @reg.operation(
        "ctr_removeacl",
        description="Remove all extended ACL entries of a /lab entry (setfacl -b)",
        params=PathP,
        outputs={"path": str, "entries": list, "mask": str},
        **common,
    )
    def ctr_removeacl(ctx: OpContext, p: PathP) -> dict[str, Any]:
        _x(ctx, ["setfacl", "--remove-all", "--", _lab(p.path)], "setfacl -b")
        return _getfacl(ctx, p.path)

    @reg.operation(
        "ctr_umask_create",
        description="Create a file/dir under a given umask and report its mode",
        params=UmaskP,
        outputs={"umask": str, "path": str, "mode": str},
        **common,
    )
    def ctr_umask_create(ctx: OpContext, p: UmaskP) -> dict[str, Any]:
        script = 'umask "$1" && if [ "$3" = dir ]; then mkdir -- "$2"; else : > "$2"; fi && stat -c %a -- "$2"'
        out = _x(ctx, ["sh", "-c", script, "lf-umask", p.umask, _lab(p.path), p.kind], "umask create")
        return {"umask": p.umask.zfill(4), "path": p.path, "mode": out.strip().zfill(4)}

    @reg.operation(
        "ctr_remove",
        description="Remove a /lab file or directory tree this experiment created (lab cleanup)",
        params=PathP,
        outputs={"path": str, "removed": bool},
        **common,
    )
    def ctr_remove(ctx: OpContext, p: PathP) -> dict[str, Any]:
        _x(ctx, ["rm", "-r", "--one-file-system", "--", _lab(p.path)], "rm")
        res = ctx.lab().exec(["test", "-e", _lab(p.path)], timeout=min(10.0, ctx.remaining()))
        return {"path": p.path, "removed": res.returncode != 0}

    @reg.operation(
        "ctr_su",
        description="Switch user with `su` (as root: no password; as a lab user: refused without one)",
        params=SuP,
        outputs={"user": str, "as_user": str, "switched": bool, "effective_user": str, "uid": int},
        **common,
    )
    def ctr_su(ctx: OpContext, p: SuP) -> dict[str, Any]:
        # constant command string; the target account is a separate, validated argv entry
        argv = ["su", "-s", "/bin/sh", "-c", "id -un; id -u", p.user]
        res = ctx.lab().exec(argv, user=p.as_user, stdin=b"", timeout=min(15.0, ctx.remaining()))
        ctx.exec_log.append(res)
        lines = res.text().split()
        switched = res.returncode == 0 and len(lines) == 2
        return {
            "user": p.user,
            "as_user": p.as_user or "root",
            "switched": switched,
            "effective_user": lines[0] if switched else "",
            "uid": int(lines[1]) if switched else -1,
        }


def _getfacl(ctx: OpContext, path: str) -> dict[str, Any]:
    out = _x(ctx, ["getfacl", "--omit-header", "--absolute-names", "--", _lab(path)], "getfacl")
    entries = [ln.split("#")[0].strip() for ln in out.splitlines() if ln.strip()]
    mask = next((e.split(":")[2] for e in entries if e.startswith("mask::")), "")
    return {"path": path, "entries": entries, "mask": mask}
