"""Fault injectors, recovery actions and health probes (FLT-01, 02, 06, 07, 10; REC-*).

Every fault acts only on something this run owns, or on the LinuxForge default lab:

* run-owned workspace files (modify, chmod) and their run-owned snapshots;
* a run-owned loopback responder (``nc -l -k 127.0.0.1 <port>``, argv fixed here);
* the run's own lab container, or one service of the default Compose lab (label-verified).

Each ``fault_*`` operation verifies its own effect and returns ``confirmed`` (REC-003). A process
that a fault killed is reaped and *retired*: its PID may be reused afterwards, so it is never
signalled again, and only its name and port are kept for the replacement.
"""

from __future__ import annotations

import hashlib
import os
import socket
import stat
import time
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from linuxforge.core.context import OpContext, OwnedProcess
from linuxforge.core.errors import OperationError, SafetyViolation
from linuxforge.core.registry import NoParams, OperationRegistry
from linuxforge.operations.files import RelPath
from linuxforge.operations.process import MAX_OWNED, ProcName, _stat, _verify_identity

SNAPSHOT_SUFFIX = ".lfsnap"
LISTEN_PORTS = range(19000, 19500)  # outside the lab's 18000-18998 range
LabService = Literal["web", "ssh", "dns"]
SETTLE_SECONDS = 1.5


class _P(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class PathP(_P):
    path: RelPath


class ModifyP(_P):
    path: RelPath
    line: str = Field(default="tampered by LinuxForge fault FLT-07", pattern=r"^[A-Za-z0-9 ._=:-]{1,80}$")


class ChmodP(_P):
    path: RelPath
    mode: Literal["000", "0000", "200", "0200", "400", "0400"] = "000"


class NameP(_P):
    name: ProcName


class ServiceP(_P):
    service: LabService


class CtrPathP(_P):
    path: RelPath


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _mode(ctx: OpContext, path: str) -> str:
    return f"{stat.S_IMODE(ctx.ensure_workspace().stat_entry(path).st_mode):04o}"


def _connects(port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def _free_port() -> int:
    for port in LISTEN_PORTS:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise OperationError("no free 127.0.0.1 port for the owned listener")


def _spawn_listener(ctx: OpContext, name: str, port: int) -> OwnedProcess:
    popen = ctx.executor.spawn(["nc", "-l", "-k", "127.0.0.1", str(port)])
    st = _stat(popen.pid)
    proc = OwnedProcess(name, popen, st["start_ticks"], port=port)
    ctx.processes[name] = proc
    deadline = time.monotonic() + min(5.0, ctx.remaining())
    while time.monotonic() < deadline:
        if popen.poll() is not None:
            raise OperationError(f"listener {name!r} exited at start (port {port} taken?)")
        if _connects(port, 0.2):
            return proc
        time.sleep(0.05)
    raise OperationError(f"listener {name!r} did not accept connections on 127.0.0.1:{port}")


def _lab_container(ctx: OpContext, service: str) -> tuple[Any, str]:
    from linuxforge.lab.environment import Lab, _both_labels, container_name

    lab = Lab(ctx.executor)
    name = container_name(service)
    match = [c for c in lab.owned_containers() if c["name"] == name]
    if not match or not _both_labels(match[0]["labels"]):
        raise SafetyViolation(f"{name} is not a labelled LinuxForge lab container; refused")
    return lab, name


def _state(ctx: OpContext, docker: Any, name: str) -> str:
    res = docker("inspect", "--format", "{{.State.Status}}", name, timeout=min(15.0, ctx.remaining()))
    ctx.exec_log.append(res)
    return res.text().strip() if res.ok else "missing"


def _wait_state(ctx: OpContext, docker: Any, name: str, want: str, seconds: float) -> str:
    end = time.monotonic() + min(seconds, ctx.remaining())
    state = _state(ctx, docker, name)
    while state != want and time.monotonic() < end:
        time.sleep(0.2)
        state = _state(ctx, docker, name)
    return state


def _session(ctx: OpContext) -> Any:
    """The run's lab container, only if this run already started it (probes never create one)."""
    s = ctx.lab_session
    if s is None or not s.started:
        raise OperationError("this run has no lab container")
    return s


def register(reg: OperationRegistry) -> None:
    native: dict[str, Any] = {
        "backends": {"native"},
        "side_effect": "workspace",
        "requires": {"non_root"},
        "default_timeout": 10.0,
        "max_timeout": 30.0,
    }

    # ------------------------------------------------------------------ files (FLT-06, FLT-07)
    @reg.operation(
        "ws_snapshot",
        description="Keep a run-owned snapshot copy of a workspace file (the recovery source)",
        params=PathP,
        outputs={"path": str, "snapshot": str, "sha256": str},
        **native,
    )
    def ws_snapshot(ctx: OpContext, p: PathP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        snap = p.path + SNAPSHOT_SUFFIX
        ws.copy(p.path, snap)
        return {"path": p.path, "snapshot": snap, "sha256": _sha(ws.read_bytes(snap))}

    @reg.operation(
        "ws_restore",
        description="Restore a workspace file from its run-owned snapshot and verify the checksum",
        params=PathP,
        outputs={"path": str, "sha256": str, "restored": bool},
        **native,
    )
    def ws_restore(ctx: OpContext, p: PathP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        data = ws.read_bytes(p.path + SNAPSHOT_SUFFIX)
        ws.replace_content(p.path, data)
        now = _sha(ws.read_bytes(p.path))
        return {"path": p.path, "sha256": now, "restored": now == _sha(data)}

    @reg.operation(
        "fault_file_modify",
        description="FAULT: append a line to a run-owned file; confirmed when its SHA-256 changed",
        params=ModifyP,
        outputs={"path": str, "sha256_before": str, "sha256_after": str, "confirmed": bool},
        **native,
    )
    def fault_file_modify(ctx: OpContext, p: ModifyP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        before = _sha(ws.read_bytes(p.path))
        ws.append(p.path, (p.line + "\n").encode())
        after = _sha(ws.read_bytes(p.path))
        return {"path": p.path, "sha256_before": before, "sha256_after": after, "confirmed": before != after}

    @reg.operation(
        "fault_file_chmod",
        description="FAULT: change the mode of a run-owned file; confirmed when the new mode is in place",
        params=ChmodP,
        outputs={"path": str, "mode_before": str, "mode_after": str, "confirmed": bool},
        **native,
    )
    def fault_file_chmod(ctx: OpContext, p: ChmodP) -> dict[str, Any]:
        ws = ctx.ensure_workspace()
        before = _mode(ctx, p.path)
        ws.chmod(p.path, int(p.mode, 8))
        after = _mode(ctx, p.path)
        return {"path": p.path, "mode_before": before, "mode_after": after,
                "confirmed": after == f"{int(p.mode, 8):04o}" and after != before}  # fmt: skip

    # ------------------------------------------------------------------ owned responder (FLT-02)
    proc_common = native | {"requires": {"non_root", "proc_fs"}}

    @reg.operation(
        "proc_listen",
        description="Start an owned loopback TCP responder (nc -l -k 127.0.0.1 <free port>)",
        params=NameP,
        outputs={"name": str, "pid": int, "port": int, "listening": bool},
        **proc_common,
    )
    def proc_listen(ctx: OpContext, p: NameP) -> dict[str, Any]:
        if p.name in ctx.processes or p.name in ctx.retired:
            raise SafetyViolation(f"process name {p.name!r} already used in this run")
        if len(ctx.processes) >= MAX_OWNED:
            raise SafetyViolation(f"at most {MAX_OWNED} owned processes per run")
        proc = _spawn_listener(ctx, p.name, _free_port())
        return {"name": p.name, "pid": proc.popen.pid, "port": proc.port or 0, "listening": True}

    @reg.operation(
        "proc_tcp_probe",
        description="PROBE: does the owned responder accept a TCP connection on its port?",
        params=NameP,
        outputs={"name": str, "pid": int, "port": int, "alive": bool, "responds": bool},
        probe=True,
        **proc_common,
    )
    def proc_tcp_probe(ctx: OpContext, p: NameP) -> dict[str, Any]:
        proc = ctx.processes.get(p.name)
        if proc is None:
            gone = ctx.retired.get(p.name)
            if gone is None or gone.port is None:
                raise SafetyViolation(f"no listener named {p.name!r} in this run")
            return {"name": p.name, "pid": 0, "port": gone.port, "alive": False, "responds": _connects(gone.port)}
        if proc.port is None:
            raise SafetyViolation(f"{p.name!r} is not a listener")
        alive = proc.popen.poll() is None
        return {"name": p.name, "pid": proc.popen.pid, "port": proc.port, "alive": alive,
                "responds": alive and _connects(proc.port)}  # fmt: skip

    @reg.operation(
        "fault_proc_kill",
        description="FAULT: SIGKILL an owned process (identity-checked), reap and retire it",
        params=NameP,
        outputs={"name": str, "pid": int, "returncode": int, "confirmed": bool},
        **proc_common,
    )
    def fault_proc_kill(ctx: OpContext, p: NameP) -> dict[str, Any]:
        proc = ctx.processes.get(p.name)
        if proc is None:
            raise SafetyViolation(f"no process named {p.name!r} was started by this run")
        _verify_identity(proc)  # the PID still denotes our unreaped child
        os.kill(proc.popen.pid, 9)
        rc = proc.popen.wait(timeout=min(5.0, ctx.remaining()))
        ctx.executor.stop_owned(proc.popen)  # reaped already; drops the group from the ledger
        del ctx.processes[p.name]
        ctx.retired[p.name] = proc
        return {"name": p.name, "pid": proc.popen.pid, "returncode": rc, "confirmed": rc == -9}

    @reg.operation(
        "proc_replace",
        description="RECOVERY: start a replacement responder on the retired process's port",
        params=NameP,
        outputs={"name": str, "pid": int, "previous_pid": int, "port": int},
        **proc_common,
    )
    def proc_replace(ctx: OpContext, p: NameP) -> dict[str, Any]:
        if p.name in ctx.processes:
            alive = ctx.processes[p.name].popen.poll() is None
            if alive:  # idempotent retry: a replacement is already running
                cur = ctx.processes[p.name]
                return {"name": p.name, "pid": cur.popen.pid, "previous_pid": cur.popen.pid, "port": cur.port or 0}
            raise SafetyViolation(f"{p.name!r} exited on its own; not replaced")
        old = ctx.retired.get(p.name)
        if old is None or old.port is None:
            raise SafetyViolation(f"no retired listener named {p.name!r} in this run")
        new = _spawn_listener(ctx, p.name, old.port)
        return {"name": p.name, "pid": new.popen.pid, "previous_pid": old.popen.pid, "port": old.port}

    # ------------------------------------------------------------------ default lab service (FLT-01)
    lab_rw: dict[str, Any] = {
        "backends": {"docker"},
        "side_effect": "lab",
        "requires": {"docker_rootless", "lab_running"},
        "default_timeout": 30.0,
        "max_timeout": 60.0,
    }

    @reg.operation(
        "fault_lab_stop",
        description="FAULT: stop one service container of the default lab (label-verified)",
        params=ServiceP,
        outputs={"service": str, "state_before": str, "state_after": str, "confirmed": bool},
        **lab_rw,
    )
    def fault_lab_stop(ctx: OpContext, p: ServiceP) -> dict[str, Any]:
        lab, name = _lab_container(ctx, p.service)
        before = _state(ctx, lab._docker, name)
        res = lab._docker("stop", "--time", "5", name, timeout=min(30.0, ctx.remaining()))
        ctx.exec_log.append(res)
        after = _wait_state(ctx, lab._docker, name, "exited", 10)
        return {"service": p.service, "state_before": before, "state_after": after,
                "confirmed": res.ok and before == "running" and after == "exited"}  # fmt: skip

    @reg.operation(
        "lab_service_start",
        description="RECOVERY/CLEANUP: start a stopped default-lab service container (idempotent)",
        params=ServiceP,
        outputs={"service": str, "state": str, "started": bool},
        **lab_rw,
    )
    def lab_service_start(ctx: OpContext, p: ServiceP) -> dict[str, Any]:
        lab, name = _lab_container(ctx, p.service)
        if _state(ctx, lab._docker, name) == "running":
            return {"service": p.service, "state": "running", "started": False}
        res = lab._docker("start", name, timeout=min(30.0, ctx.remaining()))
        ctx.exec_log.append(res)
        if not res.ok:
            raise OperationError(f"docker start {name} failed: {res.text('stderr').strip()[-200:]}")
        state = _wait_state(ctx, lab._docker, name, "running", 15)
        if state == "running":  # a crash-looping entrypoint is "running" for a moment: settle, re-check
            time.sleep(min(SETTLE_SECONDS, max(ctx.remaining() - 1, 0)))
            state = _state(ctx, lab._docker, name)
        if state != "running":
            logs = lab._docker("logs", "--tail", "3", name, timeout=min(15.0, ctx.remaining()))
            last = (logs.text("stderr").strip() or logs.text().strip()).splitlines()[-1:] or ["?"]
            raise OperationError(f"{name} did not stay running (state {state}): {last[0][:200]}")
        return {"service": p.service, "state": state, "started": True}

    # ------------------------------------------------------------------ run-owned container (FLT-10)
    ctr_rw: dict[str, Any] = {
        "backends": {"docker"},
        "side_effect": "lab",
        "requires": {"docker_rootless", "docker_lab_image"},
        "default_timeout": 30.0,
        "max_timeout": 60.0,
    }
    ctr_ro = ctr_rw | {"side_effect": "read_only", "default_timeout": 15.0}

    @reg.operation(
        "fault_ctr_stop",
        description="FAULT: stop this run's lab container; confirmed when it has exited",
        outputs={"container": str, "state_before": str, "state_after": str, "confirmed": bool},
        **ctr_rw,
    )
    def fault_ctr_stop(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        s = _session(ctx)
        before = _state(ctx, s.backend._docker, s.name)
        res = s.backend._docker("stop", "--time", "3", s.name, timeout=min(30.0, ctx.remaining()), check=False)
        ctx.exec_log.append(res)
        after = _wait_state(ctx, s.backend._docker, s.name, "exited", 10)
        return {"container": s.name, "state_before": before, "state_after": after,
                "confirmed": res.ok and before == "running" and after == "exited"}  # fmt: skip

    @reg.operation(
        "ctr_start",
        description="RECOVERY: start this run's stopped lab container again (idempotent)",
        outputs={"container": str, "state": str},
        **ctr_rw,
    )
    def ctr_start(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        s = _session(ctx)
        if _state(ctx, s.backend._docker, s.name) != "running":
            res = s.backend._docker("start", s.name, timeout=min(30.0, ctx.remaining()), check=False)
            ctx.exec_log.append(res)
            if not res.ok:
                raise OperationError(f"docker start {s.name} failed")
        return {"container": s.name, "state": _wait_state(ctx, s.backend._docker, s.name, "running", 15)}

    @reg.operation(
        "ctr_health",
        description="PROBE: does a command run in this run's lab container? (never starts it)",
        outputs={"running": bool, "exec_ok": bool, "uid": int},
        **ctr_ro,
    )
    def ctr_health(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        s = _session(ctx)
        running = _state(ctx, s.backend._docker, s.name) == "running"
        res = s.exec(["id", "-u"], timeout=min(10.0, ctx.remaining()))
        ctx.exec_log.append(res)
        uid = res.text().strip()
        return {"running": running, "exec_ok": res.ok, "uid": int(uid) if res.ok and uid.isdigit() else -1}

    @reg.operation(
        "ctr_sha256",
        description="SHA-256 of a file under /lab in this run's lab container (never starts it)",
        params=CtrPathP,
        outputs={"path": str, "sha256": str},
        **ctr_ro,
    )
    def ctr_sha256(ctx: OpContext, p: CtrPathP) -> dict[str, Any]:
        s = _session(ctx)
        res = s.exec(["sha256sum", "--", f"/lab/{p.path}"], timeout=min(10.0, ctx.remaining()))
        ctx.exec_log.append(res)
        if not res.ok:
            raise OperationError(f"sha256sum /lab/{p.path} failed in the lab container")
        return {"path": p.path, "sha256": res.text().split()[0]}
