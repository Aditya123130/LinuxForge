"""Container deployment, isolation and resource limits in the run's lab container (EXP-053, EXP-054, ADV-04).

Every command runs inside this run's disposable, labelled lab container (memory 128 MiB without swap,
128 pids, 1 CPU, no network). Commands are fixed argv lists defined here; YAML picks only bounded
numbers. Probes that deliberately hit a limit (fork refusal, OOM kill) stay inside the container's
cgroup, which is exactly the boundary being demonstrated; the container is checked afterwards.

Host-side reads (``/proc/self/ns/*``) are read-only and only used to compare namespace identities.
"""

from __future__ import annotations

import os
import time
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError
from linuxforge.core.registry import NoParams, OperationRegistry

CG = "/sys/fs/cgroup"
NAMESPACES = ("pid", "net", "mnt", "uts", "ipc", "cgroup", "user")
# Fork short sleeps until the pids limit refuses one. busybox ash prints "can't fork" and aborts the
# script at that point, so each successful fork is reported with one "+" line *before* the next try.
# The children exit by themselves after PROBE_SLEEP seconds; until then the cgroup is full and even
# `docker exec` cannot start a process, so follow-up reads retry for a bounded time.
PROBE_SLEEP = 3
PIDS_SCRIPT = f'i=0; while [ "$i" -lt "$1" ]; do sleep {PROBE_SLEEP} & echo +; i=$((i+1)); done; echo done'
RETRY_SECONDS = 15.0


class PidsP(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    attempts: int = Field(default=200, ge=1, le=300)


class MemP(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    mib: int = Field(default=256, ge=8, le=1024)


def _exec(ctx: OpContext, argv: list[str], timeout: float = 30.0) -> Any:
    res = ctx.lab().exec(argv, timeout=min(timeout, ctx.remaining()))
    ctx.exec_log.append(res)
    return res


def _read_cg(ctx: OpContext, *names: str) -> dict[str, str]:
    """One-line cgroup v2 interface files of the container's own cgroup, by name."""
    res = _exec(ctx, ["cat", *(f"{CG}/{n}" for n in names)])
    lines = res.text().splitlines()
    if not res.ok or len(lines) != len(names):
        raise OperationError(f"cannot read cgroup files {list(names)} in the lab container")
    return {n: line.strip() for n, line in zip(names, lines, strict=True)}


def _retry_exec(ctx: OpContext, argv: list[str]) -> Any:
    """Exec, retrying while the container's pids cgroup is full (docker exec then fails to start)."""
    deadline = time.monotonic() + min(RETRY_SECONDS, max(ctx.remaining() - 2, 0))
    while True:
        res = _exec(ctx, argv)
        if res.returncode in (0, 1) or time.monotonic() >= deadline:
            return res
        time.sleep(0.5)


def _int(value: str, what: str) -> int:
    if value == "max":
        return -1
    try:
        return int(value)
    except ValueError:
        raise OperationError(f"unexpected {what} value {value!r}") from None


def _oom_kills(ctx: OpContext) -> int:
    res = _exec(ctx, ["cat", f"{CG}/memory.events"])
    if not res.ok:
        raise OperationError("cannot read memory.events in the lab container")
    for line in res.text().splitlines():
        k, _, v = line.partition(" ")
        if k == "oom_kill":
            return int(v)
    raise OperationError("memory.events has no oom_kill counter")


def register(reg: OperationRegistry) -> None:
    common: dict[str, Any] = {
        "backends": {"docker"},
        "side_effect": "lab",  # the first call starts this run's lab container
        "requires": {"docker_rootless", "docker_lab_image"},
        "default_timeout": 60.0,
        "max_timeout": 120.0,
    }

    @reg.operation(
        "ctr_cgroup_limits",
        description="cgroup v2 limits and usage of this run's lab container (memory, pids, cpu)",
        outputs={"cgroup_v2": bool, "memory_max_bytes": int, "memory_swap_max_bytes": int, "pids_max": int,
                 "cpu_quota_us": int, "cpu_period_us": int, "memory_current_bytes": int, "pids_current": int},
        **common,
    )  # fmt: skip
    def ctr_cgroup_limits(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        v = _read_cg(ctx, "cgroup.controllers", "memory.max", "memory.swap.max", "pids.max", "cpu.max",
                     "memory.current", "pids.current")  # fmt: skip
        quota, _sep, period = v["cpu.max"].partition(" ")
        return {
            "cgroup_v2": bool(v["cgroup.controllers"]),
            "memory_max_bytes": _int(v["memory.max"], "memory.max"),
            "memory_swap_max_bytes": _int(v["memory.swap.max"], "memory.swap.max"),
            "pids_max": _int(v["pids.max"], "pids.max"),
            "cpu_quota_us": _int(quota, "cpu.max quota"),
            "cpu_period_us": _int(period or "0", "cpu.max period"),
            "memory_current_bytes": _int(v["memory.current"], "memory.current"),
            "pids_current": _int(v["pids.current"], "pids.current"),
        }

    @reg.operation(
        "ctr_pids_probe",
        description="Try to fork N sleeps in the lab container; reports how many started and whether forks "
        "were refused by pids.max (all are killed afterwards)",
        params=PidsP,
        outputs={"attempts": int, "started": int, "fork_refused": bool, "pids_max": int, "pids_after": int},
        **common,
    )
    def ctr_pids_probe(ctx: OpContext, p: PidsP) -> dict[str, Any]:
        limit = _int(_read_cg(ctx, "pids.max")["pids.max"], "pids.max")
        res = _exec(ctx, ["sh", "-c", PIDS_SCRIPT, "pids_probe", str(p.attempts)], timeout=60)
        lines = res.text().split()
        started = lines.count("+")
        err = res.text("stderr")
        if "done" not in lines and "can't fork" not in err and "Resource temporarily unavailable" not in err:
            raise OperationError(f"pids probe ended unexpectedly (exit {res.returncode})")
        time.sleep(PROBE_SLEEP)  # the children exit by themselves
        cur = _retry_exec(ctx, ["cat", f"{CG}/pids.current"])
        if cur.returncode != 0:
            raise OperationError("pids.current unreadable after the probe (cgroup still full)")
        after = _int(cur.text().strip(), "pids.current")
        return {"attempts": p.attempts, "started": started, "pids_max": limit, "pids_after": after,
                "fork_refused": "can't fork" in err or "Resource temporarily unavailable" in err}  # fmt: skip

    @reg.operation(
        "ctr_pids_reap",
        description="CLEANUP: kill leftover pids-probe children (exact command line 'sleep 3') in the lab "
        "container; the container's own main process is never matched",
        outputs={"killed": bool, "pids_current": int},
        **common,
    )
    def ctr_pids_reap(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        res = _retry_exec(ctx, ["pkill", "-KILL", "-x", "-f", f"sleep {PROBE_SLEEP}"])
        if res.returncode not in (0, 1):  # 1 = nothing matched
            raise OperationError(f"pkill failed in the lab container (exit {res.returncode})")
        current = _int(_read_cg(ctx, "pids.current")["pids.current"], "pids.current")
        return {"killed": res.returncode == 0, "pids_current": current}

    @reg.operation(
        "ctr_memory_probe",
        description="Allocate one N MiB buffer (dd bs=N) in the lab container; reports the exit code and "
        "whether the cgroup OOM killer fired (memory.events oom_kill)",
        params=MemP,
        outputs={"mib": int, "exit_code": int, "oom_kills_before": int, "oom_kills_after": int,
                 "oom_killed": bool, "container_alive": bool},
        **common,
    )  # fmt: skip
    def ctr_memory_probe(ctx: OpContext, p: MemP) -> dict[str, Any]:
        before = _oom_kills(ctx)
        res = _exec(ctx, ["dd", "if=/dev/zero", "of=/dev/null", f"bs={p.mib}M", "count=1"], timeout=60)
        after = _oom_kills(ctx)
        alive = _exec(ctx, ["true"]).ok
        rc = -1 if res.returncode is None else res.returncode
        return {"mib": p.mib, "exit_code": rc, "oom_kills_before": before, "oom_kills_after": after,
                "oom_killed": after > before and rc == 137, "container_alive": alive}  # fmt: skip

    @reg.operation(
        "ctr_isolation",
        description="Namespaces, capabilities, network interfaces and identity of the lab container compared "
        "with this LinuxForge process (host side is read-only /proc/self/ns)",
        outputs={"isolated_namespaces": list, "shared_namespaces": list, "shared_count": int, "cap_eff": str,
                 "cap_eff_is_full": bool, "interfaces": list, "interfaces_joined": str, "pid1_comm": str,
                 "uid": int, "hostname_differs": bool, "image_id": str},
        **common,
    )  # fmt: skip
    def ctr_isolation(ctx: OpContext, _: NoParams) -> dict[str, Any]:
        argv = ["readlink", *(f"/proc/self/ns/{n}" for n in NAMESPACES)]
        res = _exec(ctx, argv)
        inner = res.text().split()
        if not res.ok or len(inner) != len(NAMESPACES):
            raise OperationError("cannot read namespace links in the lab container")
        isolated: list[str] = []
        shared: list[str] = []
        for name, link in zip(NAMESPACES, inner, strict=True):
            (shared if os.readlink(f"/proc/self/ns/{name}") == link else isolated).append(name)
        status = _exec(ctx, ["cat", "/proc/1/status"]).text()
        cap_eff = next((ln.split()[1] for ln in status.splitlines() if ln.startswith("CapEff:")), "")
        comm = _exec(ctx, ["cat", "/proc/1/comm"]).text().strip()
        ifaces = sorted(_exec(ctx, ["ls", "/sys/class/net"]).text().split())
        uid = _exec(ctx, ["id", "-u"]).text().strip()
        host = _exec(ctx, ["cat", "/proc/sys/kernel/hostname"]).text().strip()
        session = ctx.lab_session
        with open("/proc/self/status", encoding="ascii") as fh:  # this process's bounding set = "all caps" here
            host_bnd = next((ln.split()[1] for ln in fh if ln.startswith("CapBnd:")), "0")
        full = bool(cap_eff) and int(cap_eff, 16) == int(host_bnd, 16)
        return {
            "isolated_namespaces": isolated, "shared_namespaces": shared,
            "cap_eff": cap_eff, "cap_eff_is_full": full, "shared_count": len(shared),
            "interfaces": ifaces, "interfaces_joined": ",".join(ifaces), "pid1_comm": comm,
            "uid": int(uid) if uid.isdigit() else -1,
            "hostname_differs": bool(host) and host != os.uname().nodename,
            "image_id": (session.image_id or "") if session else "",
        }  # fmt: skip
