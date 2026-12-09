"""Owned-workspace filesystem operations (S03: FS-001...011, FS-020, FS-021; EXP-005...010, 020, 048, 058, 060).

All paths are workspace-relative (at most four plain components); see ``core/workspace.py`` for the
ownership rules. Real Linux tools (find, grep, sha256sum, du, tar, lsattr, stat) run with fixed argv,
inside the run's workspace directory, never following symlinks.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import stat
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError, SafetyViolation
from linuxforge.core.registry import OperationRegistry

_COMP = r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}"
RelPath = Annotated[str, StringConstraints(pattern=rf"^{_COMP}(/{_COMP}){{0,3}}$")]
GlobPattern = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9*?._-]{1,32}$")]
SearchText = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9 ._:=-]{1,64}$")]
Text = Annotated[str, StringConstraints(max_length=4096)]


class _P(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class PathP(_P):
    path: RelPath


class WriteP(_P):
    path: RelPath
    content: Text = ""
    lines: list[Annotated[str, StringConstraints(max_length=256)]] = Field(default_factory=list, max_length=64)


class ReadP(_P):
    path: RelPath
    follow: bool = False


class TwoPathP(_P):
    src: RelPath
    dst: RelPath


class LinkP(_P):
    target: RelPath
    path: RelPath


class FindP(_P):
    name: GlobPattern
    type: Literal["f", "d", "l", "any"] = "any"


class GrepP(_P):
    text: SearchText
    ignore_case: bool = False


class ChgrpP(_P):
    path: RelPath
    group: Literal["primary", "supplementary"] = "primary"


class TarP(_P):
    archive: RelPath
    members: list[RelPath] = Field(min_length=1, max_length=16)


class UntarP(_P):
    archive: RelPath
    into: RelPath


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _kind(st: os.stat_result) -> str:
    if stat.S_ISLNK(st.st_mode):
        return "symlink"
    if stat.S_ISDIR(st.st_mode):
        return "directory"
    if stat.S_ISREG(st.st_mode):
        return "file"
    return "other"


def _run_in_ws(ctx: OpContext, argv: list[str], what: str) -> str:
    ws = ctx.ensure_workspace()
    res = ctx.executor.run(argv, timeout=ctx.remaining(), cwd=str(ws.root))
    ctx.exec_log.append(res)
    if not res.ok:
        msg = (res.text("stderr").strip().splitlines() or [f"exit {res.returncode}"])[-1][:200]
        raise OperationError(f"{what} failed: {msg}")
    return res.text()


def register(reg: OperationRegistry) -> None:
    common: dict[str, Any] = {
        "backends": {"native"},
        "side_effect": "workspace",
        "requires": {"non_root"},
        "default_timeout": 10.0,
        "max_timeout": 60.0,
    }

    @reg.operation(
        "ws_mkdir",
        description="Create a directory in the owned workspace (mode 0700)",
        params=PathP,
        outputs={"path": str, "is_dir": bool, "mode": str},
        **common,
    )
    def ws_mkdir(ctx: OpContext, p: PathP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws.mkdir(p.path)
        st = ws.stat_entry(p.path)
        return {"path": p.path, "is_dir": stat.S_ISDIR(st.st_mode), "mode": f"{stat.S_IMODE(st.st_mode):04o}"}

    @reg.operation(
        "ws_write",
        description="Create a new text file (content and/or lines) in the workspace",
        params=WriteP,
        outputs={"path": str, "size": int, "sha256": str, "line_count": int},
        **common,
    )
    def ws_write(ctx: OpContext, p: WriteP) -> dict[str, Any]:
        data = (p.content + "".join(f"{ln}\n" for ln in p.lines)).encode()
        ctx.ensure_workspace().write_file(p.path, data, mode=0o600)
        return {"path": p.path, "size": len(data), "sha256": _sha(data), "line_count": data.count(b"\n")}

    @reg.operation(
        "ws_append",
        description="Append text to a file this run created",
        params=WriteP,
        outputs={"path": str, "size": int, "sha256": str},
        **common,
    )
    def ws_append(ctx: OpContext, p: WriteP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws.append(p.path, (p.content + "".join(f"{ln}\n" for ln in p.lines)).encode())
        data = ws.read_bytes(p.path)
        return {"path": p.path, "size": len(data), "sha256": _sha(data)}

    @reg.operation(
        "ws_read",
        description="Read a workspace file (optionally through one symlink of this run)",
        params=ReadP,
        outputs={"path": str, "content": str, "size": int, "sha256": str},
        **common,
    )
    def ws_read(ctx: OpContext, p: ReadP) -> dict[str, Any]:
        data = ctx.ensure_workspace().read_bytes(p.path, follow=p.follow, limit=64 * 1024)
        return {"path": p.path, "content": data.decode("utf-8", "replace"), "size": len(data), "sha256": _sha(data)}

    @reg.operation(
        "ws_try_read",
        description="Try to read through a path; reports dangling links instead of failing",
        params=ReadP,
        outputs={"path": str, "readable": bool, "error": str},
        **common,
    )
    def ws_try_read(ctx: OpContext, p: ReadP) -> dict[str, Any]:
        try:
            ctx.ensure_workspace().read_bytes(p.path, follow=p.follow, limit=64 * 1024)
        except FileNotFoundError:
            return {"path": p.path, "readable": False, "error": "ENOENT"}
        except PermissionError:
            return {"path": p.path, "readable": False, "error": "EACCES"}
        return {"path": p.path, "readable": True, "error": ""}

    @reg.operation(
        "ws_copy",
        description="Copy a file of this run to a new file (content duplicated, new inode)",
        params=TwoPathP,
        outputs={"src": str, "dst": str, "same_content": bool, "same_inode": bool},
        **common,
    )
    def ws_copy(ctx: OpContext, p: TwoPathP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws.copy(p.src, p.dst)
        a, b = ws.stat_entry(p.src), ws.stat_entry(p.dst)
        return {
            "src": p.src,
            "dst": p.dst,
            "same_content": ws.read_bytes(p.src) == ws.read_bytes(p.dst),
            "same_inode": a.st_ino == b.st_ino,
        }

    @reg.operation(
        "ws_move",
        description="Move/rename an entry of this run (inode preserved, never overwrites)",
        params=TwoPathP,
        outputs={"src": str, "dst": str, "src_exists": bool, "inode_preserved": bool},
        **common,
    )
    def ws_move(ctx: OpContext, p: TwoPathP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ino = ws.stat_entry(p.src).st_ino
        ws.rename(p.src, p.dst)
        try:
            ws.stat_entry(p.src)
            src_exists = True
        except FileNotFoundError:
            src_exists = False
        return {
            "src": p.src,
            "dst": p.dst,
            "src_exists": src_exists,
            "inode_preserved": ws.stat_entry(p.dst).st_ino == ino,
        }

    @reg.operation(
        "ws_hardlink",
        description="Create a hard link to a file of this run",
        params=LinkP,
        outputs={"path": str, "same_inode": bool, "link_count": int},
        **common,
    )
    def ws_hardlink(ctx: OpContext, p: LinkP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws.hardlink(p.target, p.path)
        a, b = ws.stat_entry(p.target), ws.stat_entry(p.path)
        return {"path": p.path, "same_inode": a.st_ino == b.st_ino, "link_count": b.st_nlink}

    @reg.operation(
        "ws_symlink",
        description="Create a symbolic link whose target stays inside the workspace",
        params=LinkP,
        outputs={"path": str, "target": str, "is_symlink": bool, "different_inode": bool},
        **common,
    )
    def ws_symlink(ctx: OpContext, p: LinkP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        parent = "/".join(p.path.split("/")[:-1])
        rel_target = p.target[len(parent) + 1 :] if parent and p.target.startswith(parent + "/") else p.target
        if parent and rel_target == p.target:
            raise SafetyViolation("symlink target must be inside the link's own directory")
        ws.symlink(rel_target, p.path)
        st = ws.stat_entry(p.path)
        try:
            other = ws.stat_entry(p.target).st_ino != st.st_ino
        except FileNotFoundError:
            other = True
        return {
            "path": p.path,
            "target": ws.readlink(p.path),
            "is_symlink": stat.S_ISLNK(st.st_mode),
            "different_inode": other,
        }

    @reg.operation(
        "ws_stat_entry",
        description="Type, mode, size, link count and inode of any workspace entry",
        params=PathP,
        outputs={
            "path": str,
            "type": str,
            "mode": str,
            "size": int,
            "links": int,
            "inode": int,
            "uid_is_me": bool,
            "gid": int,
        },
        **common,
    )
    def ws_stat_entry(ctx: OpContext, p: PathP) -> dict[str, Any]:
        st = ctx.ensure_workspace().stat_entry(p.path)
        return {
            "path": p.path,
            "type": _kind(st),
            "mode": f"{stat.S_IMODE(st.st_mode):04o}",
            "size": st.st_size,
            "links": st.st_nlink,
            "inode": st.st_ino,
            "uid_is_me": st.st_uid == os.geteuid(),
            "gid": st.st_gid,
        }

    @reg.operation(
        "ws_list",
        description="All entries this run created that still exist",
        outputs={"entries": list, "count": int},
        **common,
    )
    def ws_list(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        entries = ctx.ensure_workspace().walk()
        return {"entries": entries, "count": len(entries)}

    @reg.operation(
        "ws_remove_entry",
        description="Remove a file, link or empty directory this run created",
        params=PathP,
        outputs={"path": str, "removed": bool},
        **common,
    )
    def ws_remove_entry(ctx: OpContext, p: PathP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws.remove(p.path)
        try:
            ws.stat_entry(p.path)
            gone = False
        except FileNotFoundError:
            gone = True
        return {"path": p.path, "removed": gone}

    @reg.operation(
        "ws_find",
        description="Run `find` in the workspace (never follows symlinks) by name and type",
        params=FindP,
        outputs={"matches": list, "count": int},
        **common,
    )
    def ws_find(ctx: OpContext, p: FindP) -> dict[str, Any]:
        argv = ["find", "-P", ".", "-mindepth", "1", "-name", p.name]
        if p.type != "any":
            argv += ["-type", p.type]
        out = _run_in_ws(ctx, argv, "find")
        matches = sorted(ln[2:] for ln in out.splitlines() if ln.startswith("./"))
        return {"matches": matches, "count": len(matches)}

    @reg.operation(
        "ws_grep",
        description="Run `grep -rnF` (fixed string, no symlink following) over the workspace",
        params=GrepP,
        outputs={"files": list, "matches": list, "count": int},
        **common,
    )
    def ws_grep(ctx: OpContext, p: GrepP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        argv = ["grep", "-rnF", *(["-i"] if p.ignore_case else []), "--exclude", ".linuxforge-owned", "-e", p.text, "."]
        res = ctx.executor.run(argv, timeout=ctx.remaining(), cwd=str(ws.root))
        ctx.exec_log.append(res)
        if res.returncode not in (0, 1):  # 1 = no match
            raise OperationError(f"grep failed: exit {res.returncode}")
        lines = sorted(ln[2:] if ln.startswith("./") else ln for ln in res.text().splitlines() if ln)
        return {"files": sorted({ln.split(":", 1)[0] for ln in lines}), "matches": lines, "count": len(lines)}

    @reg.operation(
        "ws_sha256",
        description="SHA-256 of a workspace file by `sha256sum` and by Python, compared",
        params=PathP,
        outputs={"path": str, "sha256": str, "tool_agrees": bool},
        probe=True,
        **common,
    )
    def ws_sha256(ctx: OpContext, p: PathP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws._require_owned(p.path)
        out = _run_in_ws(ctx, ["sha256sum", "--", p.path], "sha256sum")
        tool = out.split()[0] if out.split() else ""
        mine = _sha(ws.read_bytes(p.path))
        return {"path": p.path, "sha256": mine, "tool_agrees": tool == mine}

    @reg.operation(
        "ws_disk_usage",
        description="Bytes used by the workspace (`du -sb`) and by its filesystem (`df`)",
        outputs={"workspace_bytes": int, "apparent_file_bytes": int, "fs_available": int},
        **common,
    )
    def ws_disk_usage(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        du = _run_in_ws(ctx, ["du", "-sb", "."], "du")
        df = _run_in_ws(ctx, ["df", "-B1", "--output=avail", "."], "df").split()
        files = sum(ws.stat_entry(e).st_size for e in ws.walk() if ws.kinds.get(e) == "file")
        return {"workspace_bytes": int(du.split()[0]), "apparent_file_bytes": files, "fs_available": int(df[-1])}

    @reg.operation(
        "ws_ownership",
        description="Owner and group of an entry, then chgrp to one of my own groups",
        params=ChgrpP,
        outputs={
            "path": str,
            "owner_is_me": bool,
            "gid_before": int,
            "gid_after": int,
            "group_is_mine": bool,
            "changed": bool,
        },
        **common,
    )
    def ws_ownership(ctx: OpContext, p: ChgrpP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        before = ws.stat_entry(p.path)
        others = sorted(set(os.getgroups()) - {os.getegid()})
        target = others[0] if p.group == "supplementary" and others else os.getegid()
        ws.chgrp(p.path, target)
        after = ws.stat_entry(p.path)
        return {
            "path": p.path,
            "owner_is_me": after.st_uid == os.geteuid(),
            "gid_before": before.st_gid,
            "gid_after": after.st_gid,
            "group_is_mine": after.st_gid in {os.getegid(), *os.getgroups()},
            "changed": before.st_gid != after.st_gid,
        }

    @reg.operation(
        "ws_chown_to_root",
        description="Try to give an owned file to root: an unprivileged user must get EPERM",
        params=PathP,
        outputs={"path": str, "refused": bool, "errno_name": str, "owner_unchanged": bool},
        **common,
    )
    def ws_chown_to_root(ctx: OpContext, p: PathP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        before = ws.stat_entry(p.path).st_uid
        code = ws.try_chown(p.path, 0)
        return {
            "path": p.path,
            "refused": code != 0,
            "errno_name": errno.errorcode.get(code, "OK"),
            "owner_unchanged": ws.stat_entry(p.path).st_uid == before,
        }

    @reg.operation(
        "ws_lsattr",
        description="Extended file attributes of an owned file via `lsattr`",
        params=PathP,
        outputs={"path": str, "attributes": str, "immutable": bool},
        **common,
    )
    def ws_lsattr(ctx: OpContext, p: PathP) -> dict[str, Any]:
        ctx.ensure_workspace()._require_owned(p.path)
        out = _run_in_ws(ctx, ["lsattr", "-d", "--", p.path], "lsattr").split()
        attrs = out[0] if out else ""
        return {"path": p.path, "attributes": attrs, "immutable": "i" in attrs}

    @reg.operation(
        "ws_stat_tool",
        description="`stat` output (octal mode, type, links) for an owned entry",
        params=PathP,
        outputs={"path": str, "octal": str, "type": str, "links": int},
        **common,
    )
    def ws_stat_tool(ctx: OpContext, p: PathP) -> dict[str, Any]:
        ctx.ensure_workspace()._require_owned(p.path)
        out = _run_in_ws(ctx, ["stat", "-c", "%a|%F|%h", "--", p.path], "stat").strip().split("|")
        return {"path": p.path, "octal": out[0], "type": out[1], "links": int(out[2])}

    @reg.operation(
        "ws_tar_create",
        description="Create a tar archive of owned entries (`tar --create`)",
        params=TarP,
        outputs={"archive": str, "members": list, "size": int, "sha256": str},
        **common,
    )
    def ws_tar_create(ctx: OpContext, p: TarP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        for m in p.members:
            ws._require_owned(m)
        ws._new_entry(p.archive)
        _run_in_ws(ctx, ["tar", "--create", "--file", p.archive, "--no-recursion", "--", *p.members], "tar create")
        ws._record(p.archive, "file")
        listing = _run_in_ws(ctx, ["tar", "--list", "--file", p.archive], "tar list").splitlines()
        data = ws.read_bytes(p.archive)
        return {"archive": p.archive, "members": listing, "size": len(data), "sha256": _sha(data)}

    @reg.operation(
        "ws_tar_extract",
        description="Restore a tar archive of this run into a new owned directory",
        params=UntarP,
        outputs={"into": str, "restored": list, "count": int},
        **common,
    )
    def ws_tar_extract(ctx: OpContext, p: UntarP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        ws._require_owned(p.archive)
        verbose = _run_in_ws(ctx, ["tar", "--list", "--verbose", "--file", p.archive], "tar list")
        names = _run_in_ws(ctx, ["tar", "--list", "--file", p.archive], "tar list").splitlines()
        for line, name in zip(verbose.splitlines(), names, strict=True):
            if line[:1] not in ("-", "d"):
                raise SafetyViolation(f"archive member {name!r} is not a regular file or directory; refused")
            from linuxforge.core.workspace import split_rel

            split_rel(name.rstrip("/"), "archive member")
        ws.mkdir(p.into)
        _run_in_ws(
            ctx,
            [
                "tar",
                "--extract",
                "--file",
                p.archive,
                "--directory",
                p.into,
                "--no-same-owner",
                # into a directory created just above, so nothing can be overwritten; --keep-old-files makes
                # that explicit (GNU tar refuses it together with --no-overwrite-dir: HRD-028)
                "--keep-old-files",
                "--delay-directory-restore",
            ],
            "tar extract",
        )
        restored = ws.adopt(p.into)
        return {"into": p.into, "restored": sorted(r[len(p.into) + 1 :] for r in restored), "count": len(restored)}

    @reg.operation(
        "evidence_roundtrip",
        description="Write a small evidence bundle in the workspace, verify it, "
        "tamper one byte and verify again (EXP-060)",
        outputs={"files": int, "verified_intact": bool, "tamper_detected": bool, "problems_after": int},
        **common,
    )
    def evidence_roundtrip(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        from linuxforge.evidence.verify import verify_bundle
        from linuxforge.evidence.writer import REQUIRED_FILES, write_bundle

        ws = ctx.ensure_workspace()
        ws.mkdir("bundles")
        run_id = ctx.run_id
        result = json.dumps({"run_id": run_id, "experiment": "EXP-060", "status": "PASS"}).encode()
        files = {n: b"{}\n" for n in REQUIRED_FILES if n not in ("SHA256SUMS", "manifest.json")}
        files["result.json"] = result
        path = write_bundle(ws.root / "bundles", run_id, files, {"experiment_id": "EXP-060", "status": "PASS"})
        ws.adopt("bundles")
        intact = verify_bundle(path)
        target = path / "stdout.log"
        with open(target, "ab") as fh:
            fh.write(b"x")
        after = verify_bundle(path)
        return {
            "files": intact.files_checked,
            "verified_intact": intact.ok,
            "tamper_detected": not after.ok,
            "problems_after": len(after.problems),
        }
