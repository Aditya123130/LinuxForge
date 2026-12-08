"""Bash lab script operations (S06: SCR-01...25; EXP-043...048).

YAML names one of LinuxForge's *own* packaged scripts (``scripts/bash_lab/*.sh``) and passes plain
string arguments as separate argv entries; it can never supply script text. Natively the script runs
with the bounded executor (minimal environment, timeout, output cap) and *always* inside an owned
workspace directory (the named ``workdir`` or a run-owned scratch directory; never LinuxForge's own
working directory), and whatever it creates there is adopted so cleanup removes it. In the lab container the
script text is streamed to ``bash -s`` over stdin (no host mount is needed).

Scripts print ``key=value`` result lines; they are returned as ``results`` so assertions can check
individual values (``step.results.key``).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from linuxforge.core.context import OpContext
from linuxforge.core.errors import SafetyViolation
from linuxforge.core.registry import OperationRegistry
from linuxforge.operations.files import RelPath

ScriptName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{1,40}\.sh$")]
Arg = Annotated[str, StringConstraints(max_length=256)]
KV_RE = re.compile(r"^([a-z][a-z0-9_]{0,40})=(.*)$")
CONTAINER_WORKDIR = "/lab"
DEFAULT_WORKDIR = "bash-lab-scratch"  # run-owned cwd for scripts that name no workdir


def bash_lab_dir() -> Path:
    pkg = Path(__file__).resolve().parent.parent / "_bash_lab"
    if pkg.is_dir():
        return pkg
    return Path(__file__).resolve().parents[3] / "scripts" / "bash_lab"


def script_path(name: str) -> Path:
    base = bash_lab_dir()
    path = base / name
    if not path.is_file() or path.is_symlink() or path.resolve().parent != base.resolve():
        raise SafetyViolation(f"{name!r} is not a packaged LinuxForge Bash lab script")
    return path


class RunP(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    script: ScriptName
    args: list[Arg] = Field(default_factory=list, max_length=16)
    stdin: Annotated[str, StringConstraints(max_length=4096)] | None = None
    workdir: RelPath | None = None


class CtrRunP(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    script: ScriptName
    args: list[Arg] = Field(default_factory=list, max_length=16)
    timeout: float = Field(default=30.0, gt=0, le=150)


def _results(stdout: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in stdout.splitlines():
        m = KV_RE.match(line.strip())
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _summary(res: Any) -> dict[str, Any]:
    stdout, stderr = res.text(), res.text("stderr")
    return {
        "exit_code": res.returncode if res.returncode is not None else -1,
        "stdout": stdout,
        "stderr": stderr,
        "lines": [ln.rstrip() for ln in stdout.splitlines()],
        "results": _results(stdout),
        "truncated": res.stdout_truncated or res.stderr_truncated,
    }


OUTPUTS = {
    "script": str,
    "exit_code": int,
    "stdout": str,
    "stderr": str,
    "lines": list,
    "results": dict,
    "truncated": bool,
}


# Natively a script runs as the invoking user, so a path argument could name any file that user can read
# or write. Each script checks its own paths, but the boundary is enforced here too (HRD-016): no
# absolute path and no ".." component, except the explicit read-only cases below.
NATIVE_ABSOLUTE_ARGS: dict[str, frozenset[str]] = {"disk_monitor.sh": frozenset({"/"})}  # df of a mount point


def check_native_args(script: str, args: list[str]) -> None:
    allowed = NATIVE_ABSOLUTE_ARGS.get(script, frozenset())
    for arg in args:
        if arg in allowed:
            continue
        if arg.startswith("/") or arg == ".." or arg.startswith("../") or "/../" in arg or arg.endswith("/.."):
            raise SafetyViolation(
                f"argument {arg!r} to {script}: absolute paths and '..' are refused natively (workspace only)"
            )
        if arg.startswith("~"):
            raise SafetyViolation(f"argument {arg!r} to {script}: home-relative paths are refused natively")


def register(reg: OperationRegistry) -> None:
    @reg.operation(
        "bash_lab_run",
        description="Run a packaged LinuxForge Bash lab script natively (optionally inside an owned directory)",
        params=RunP,
        outputs=OUTPUTS,
        backends={"native"},
        side_effect="workspace",
        requires={"non_root"},
        default_timeout=20.0,
        max_timeout=120.0,
    )
    def bash_lab_run(ctx: OpContext, p: RunP) -> dict[str, Any]:
        path = script_path(p.script)
        check_native_args(p.script, list(p.args))
        # A script always runs inside an owned directory, never in LinuxForge's own working
        # directory: without ``workdir`` it gets a fresh run-owned scratch directory.
        ws = ctx.ensure_workspace()
        workdir = p.workdir if p.workdir is not None else DEFAULT_WORKDIR
        if p.workdir is None and DEFAULT_WORKDIR not in ws.kinds:
            ws.mkdir(DEFAULT_WORKDIR)
        ws._require_owned(workdir)
        if ws.kinds[workdir] != "dir":
            raise SafetyViolation(f"workdir {workdir!r} is not a directory of this run")
        cwd = str(ws.root / workdir)
        stdin = p.stdin.encode() if p.stdin is not None else None
        res = ctx.executor.run_packaged_script(
            path, p.args, bash_lab_dir(), timeout=ctx.remaining(), cwd=cwd, stdin_data=stdin
        )
        ctx.exec_log.append(res)
        ws.adopt(workdir)  # files the script created belong to this run and are cleaned up
        return {"script": p.script, **_summary(res)}

    @reg.operation(
        "ctr_bash_lab_run",
        description="Run a packaged Bash lab script as root inside this run's disposable lab container",
        params=CtrRunP,
        outputs=OUTPUTS,
        backends={"docker"},
        side_effect="lab",
        requires={"docker_rootless", "docker_lab_image"},
        default_timeout=60.0,
        max_timeout=180.0,
    )
    def ctr_bash_lab_run(ctx: OpContext, p: CtrRunP) -> dict[str, Any]:
        text = script_path(p.script).read_bytes()
        res = ctx.lab().exec(["bash", "-s", "--", *p.args], stdin=text, timeout=min(p.timeout, ctx.remaining()))
        ctx.exec_log.append(res)
        return {"script": p.script, **_summary(res)}
