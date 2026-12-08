"""Owned-process operations (SYS-006...009; EXP-015, EXP-016).

Only processes started by *this run* can be inspected, reniced or signalled, and only by the name
the experiment gave them; there is no PID parameter anywhere, so arbitrary processes can never be
targeted. Identity is pinned twice: the child is never reaped before cleanup (so its PID cannot be
reused) and its kernel start time is re-checked before every signal.

Side-effect class ``workspace``: like files in the run directory, these processes belong to the run
and are terminated and reaped during cleanup.
"""

from __future__ import annotations

import os
import signal
import subprocess
import time
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from linuxforge.core.context import OpContext, OwnedProcess
from linuxforge.core.errors import OperationError, SafetyViolation
from linuxforge.core.registry import OperationRegistry
from linuxforge.operations.inspect import parse_proc_stat

ProcName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,23}$")]
MAX_OWNED = 8
SIGNALS = {"SIGSTOP": signal.SIGSTOP, "SIGCONT": signal.SIGCONT, "SIGTERM": signal.SIGTERM, "SIGKILL": signal.SIGKILL}


class _P(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class StartP(_P):
    name: ProcName
    seconds: int = Field(default=60, ge=1, le=120)
    nice: int = Field(default=0, ge=0, le=19)


class NameP(_P):
    name: ProcName


class ReniceP(_P):
    name: ProcName
    increment: int = Field(ge=1, le=19)


class SignalP(_P):
    name: ProcName
    signal: Literal["SIGSTOP", "SIGCONT", "SIGTERM", "SIGKILL"]


class WaitP(_P):
    name: ProcName
    timeout: float = Field(default=5.0, gt=0, le=20)


def _stat(pid: int) -> dict[str, Any]:
    with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as fh:
        return parse_proc_stat(fh.read())


def _owned(ctx: OpContext, name: str) -> OwnedProcess:
    proc = ctx.processes.get(name)
    if proc is None:
        raise SafetyViolation(f"no process named {name!r} was started by this run")
    return proc


def _verify_identity(proc: OwnedProcess) -> dict[str, Any]:
    """Refuse to act unless the PID still denotes the process this run started."""
    try:
        st = _stat(proc.popen.pid)
    except FileNotFoundError:
        raise SafetyViolation(f"process {proc.name!r} no longer exists") from None
    if st["start_ticks"] != proc.start_ticks or st["ppid"] != os.getpid():
        raise SafetyViolation(f"PID {proc.popen.pid} no longer belongs to process {proc.name!r}; refused")
    return st


def register(reg: OperationRegistry) -> None:
    common: dict[str, Any] = {
        "backends": {"native"},
        "side_effect": "workspace",
        "requires": {"non_root", "proc_fs"},
        "default_timeout": 10.0,
        "max_timeout": 30.0,
    }

    @reg.operation(
        "proc_start",
        description="Start an owned `sleep` process (optionally at a lower priority via `nice`)",
        params=StartP,
        outputs={
            "name": str,
            "pid": int,
            "own_process_group": bool,
            "parent_is_me": bool,
            "nice": int,
            "comm": str,
        },
        **common,
    )
    def proc_start(ctx: OpContext, p: StartP) -> dict[str, Any]:
        if p.name in ctx.processes:
            raise SafetyViolation(f"process name {p.name!r} already used in this run")
        if len(ctx.processes) >= MAX_OWNED:
            raise SafetyViolation(f"at most {MAX_OWNED} owned processes per run")
        argv = ["sleep", str(p.seconds)]
        if p.nice:
            argv = ["nice", "-n", str(p.nice), *argv]
        popen = ctx.executor.spawn(argv)
        st: dict[str, Any] = {}
        for _ in range(100):  # until exec of sleep is visible (nice execs into sleep)
            st = _stat(popen.pid)
            if st["comm"] == "sleep":
                break
            time.sleep(0.01)
        ctx.processes[p.name] = OwnedProcess(p.name, popen, st["start_ticks"])
        return {
            "name": p.name,
            "pid": popen.pid,
            "own_process_group": st["pgid"] == popen.pid,
            "parent_is_me": st["ppid"] == os.getpid(),
            "nice": st["nice"],
            "comm": st["comm"],
        }

    @reg.operation(
        "proc_status",
        description="State, nice value and parent of an owned process from /proc and `ps`",
        params=NameP,
        outputs={"name": str, "state": str, "ps_state": str, "nice": int, "ps_nice": int, "alive": bool},
        **common,
    )
    def proc_status(ctx: OpContext, p: NameP) -> dict[str, Any]:
        proc = _owned(ctx, p.name)
        st = _verify_identity(proc)
        res = ctx.run(["ps", "-o", "stat=,ni=", "-p", str(proc.popen.pid)])
        fields = res.text().split()
        if not res.ok or len(fields) != 2:
            raise OperationError("ps did not report the owned process")
        return {
            "name": p.name,
            "state": st["state"],
            "ps_state": fields[0][0],
            "nice": st["nice"],
            "ps_nice": int(fields[1]),
            "alive": st["state"] != "Z",
        }

    @reg.operation(
        "proc_renice",
        description="Raise the nice value of an owned process, then show that lowering it is refused",
        params=ReniceP,
        outputs={"name": str, "before": int, "after": int, "lower_refused": bool},
        **common,
    )
    def proc_renice(ctx: OpContext, p: ReniceP) -> dict[str, Any]:
        proc = _owned(ctx, p.name)
        before = _verify_identity(proc)["nice"]
        target = min(before + p.increment, 19)
        os.setpriority(os.PRIO_PROCESS, proc.popen.pid, target)
        after = _verify_identity(proc)["nice"]
        try:
            os.setpriority(os.PRIO_PROCESS, proc.popen.pid, before)  # back down: needs CAP_SYS_NICE
            lower_refused = _verify_identity(proc)["nice"] != before
        except PermissionError:
            lower_refused = True
        return {"name": p.name, "before": before, "after": after, "lower_refused": lower_refused}

    @reg.operation(
        "proc_signal",
        description="Send SIGSTOP/SIGCONT/SIGTERM/SIGKILL to an owned process after re-checking its identity",
        params=SignalP,
        outputs={"name": str, "signal": str, "sent": bool, "state_after": str},
        **common,
    )
    def proc_signal(ctx: OpContext, p: SignalP) -> dict[str, Any]:
        proc = _owned(ctx, p.name)
        _verify_identity(proc)
        os.kill(proc.popen.pid, SIGNALS[p.signal])
        done = {"SIGSTOP": "T", "SIGCONT": "RSD"}.get(p.signal, "Z")  # TERM/KILL: zombie until reaped
        state = "?"
        for _ in range(200):
            state = _stat(proc.popen.pid)["state"]  # an unreaped child always has a /proc entry
            if state in done:
                break
            time.sleep(0.01)
        return {"name": p.name, "signal": p.signal, "sent": True, "state_after": state}

    @reg.operation(
        "proc_wait",
        description="Reap an owned process and report how it ended",
        params=WaitP,
        outputs={"name": str, "exited": bool, "returncode": (int, type(None)), "killed_by": str},
        **common,
    )
    def proc_wait(ctx: OpContext, p: WaitP) -> dict[str, Any]:
        proc = _owned(ctx, p.name)
        try:
            rc = proc.popen.wait(timeout=min(p.timeout, ctx.remaining()))
        except subprocess.TimeoutExpired:
            return {"name": p.name, "exited": False, "returncode": None, "killed_by": ""}
        ctx.executor.stop_owned(proc.popen)  # reaped: drop its group from the ledger
        del ctx.processes[p.name]
        killed = signal.Signals(-rc).name if rc < 0 else ""
        return {"name": p.name, "exited": True, "returncode": rc, "killed_by": killed}
