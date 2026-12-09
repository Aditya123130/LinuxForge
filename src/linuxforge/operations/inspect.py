"""Read-only system inspection operations (S02: SYS-003...015, CORE-004; FS-011 disk usage).

Every handler uses a fixed argv or a fixed /proc, /sys or /etc path defined in code. Nothing here
changes the host. Outputs are summaries chosen to be safe to publish after redaction: process
command lines, environment *values*, user names and package lists are never returned in full.
"""

from __future__ import annotations

import json
import os
import pwd
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError
from linuxforge.core.executor import SAFE_PATH
from linuxforge.core.registry import OperationRegistry

MAX_PROC_READ = 256 * 1024
STANDARD_DIRS = (
    "/bin",
    "/boot",
    "/dev",
    "/etc",
    "/home",
    "/lib",
    "/opt",
    "/proc",
    "/root",
    "/run",
    "/sbin",
    "/srv",
    "/sys",
    "/tmp",  # noqa: S108 - inspected (stat), never written
    "/usr",
    "/var",
)
DEMO_VALUE = "hello-from-linuxforge"


def _read(ctx: OpContext, absolute: str, limit: int = MAX_PROC_READ) -> str:
    path = ctx.host_path(absolute)
    with open(path, "rb") as fh:
        data = fh.read(limit + 1)
    if len(data) > limit:
        raise OperationError(f"{absolute} is larger than {limit} bytes")
    return data.decode("utf-8", errors="replace")


def _ok(res: Any, what: str) -> str:
    if not res.ok:
        msg = (res.text("stderr").strip().splitlines() or [f"exit {res.returncode}"])[-1][:200]
        raise OperationError(f"{what} failed: {msg}")
    return str(res.text())


def parse_meminfo(text: str) -> dict[str, int]:
    """/proc/meminfo -> {field: bytes}. Values are reported in kB (KiB) by the kernel."""
    out: dict[str, int] = {}
    for line in text.splitlines():
        m = re.fullmatch(r"([A-Za-z0-9_()]+):\s+(\d+)(?:\s+kB)?", line.strip())
        if m:
            out[m.group(1)] = int(m.group(2)) * (1024 if line.rstrip().endswith("kB") else 1)
    return out


def parse_free(text: str) -> dict[str, int]:
    """`free -b` -> {"total", "used", "free", "available", "swap_total"}."""
    out: dict[str, int] = {}
    for line in text.splitlines():
        parts = line.split()
        if parts[:1] == ["Mem:"] and len(parts) >= 7:
            out.update(total=int(parts[1]), used=int(parts[2]), free=int(parts[3]), available=int(parts[6]))
        elif parts[:1] == ["Swap:"] and len(parts) >= 2:
            out["swap_total"] = int(parts[1])
    if "total" not in out:
        raise OperationError("could not parse `free -b` output")
    return out


def parse_proc_stat(text: str) -> dict[str, Any]:
    """Fields of /proc/<pid>/stat that matter here (comm may contain spaces and parentheses)."""
    head, _, rest = text.rpartition(")")
    fields = rest.split()
    if not head or len(fields) < 20:
        raise OperationError("malformed /proc/<pid>/stat")
    return {
        "comm": head.split("(", 1)[1],
        "state": fields[0],
        "ppid": int(fields[1]),
        "pgid": int(fields[2]),
        "nice": int(fields[16]),
        "start_ticks": int(fields[19]),
    }


def register(reg: OperationRegistry) -> None:
    ro: dict[str, Any] = {"backends": {"native"}, "side_effect": "read_only", "default_timeout": 10.0}

    @reg.operation(
        "read_cpu_info",
        description="CPU architecture, model and logical CPU count from lscpu, cross-checked with /proc/cpuinfo",
        outputs={
            "architecture": str,
            "model_name": str,
            "logical_cpus": int,
            "cpuinfo_processors": int,
            "os_cpu_count": int,
            "threads_per_core": int,
        },
        requires={"proc_fs"},
        **ro,
    )
    def read_cpu_info(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        data = json.loads(_ok(ctx.run(["lscpu", "-J"]), "lscpu"))
        fields = {
            str(e.get("field", "")).rstrip(":"): str(e.get("data", ""))
            for e in data.get("lscpu", [])
            if isinstance(e, dict)
        }
        cpuinfo = _read(ctx, "/proc/cpuinfo", 4 * 1024 * 1024)
        return {
            "architecture": fields.get("Architecture", ""),
            "model_name": fields.get("Model name", ""),
            "logical_cpus": int(fields.get("CPU(s)", "0") or 0),
            "cpuinfo_processors": sum(1 for ln in cpuinfo.splitlines() if re.match(r"processor\s*:", ln)),
            "os_cpu_count": os.cpu_count() or 0,
            "threads_per_core": int(fields.get("Thread(s) per core", "0") or 0),
        }

    @reg.operation(
        "read_memory_info",
        description="Memory totals from /proc/meminfo and `free -b`, with a consistency check",
        outputs={
            "mem_total": int,
            "mem_available": int,
            "swap_total": int,
            "free_total": int,
            "free_available": int,
            "totals_agree": bool,
            "available_le_total": bool,
        },
        requires={"proc_fs"},
        **ro,
    )
    def read_memory_info(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        mi = parse_meminfo(_read(ctx, "/proc/meminfo"))
        fr = parse_free(_ok(ctx.run(["free", "-b"]), "free"))
        total, avail = mi.get("MemTotal", -1), mi.get("MemAvailable", -1)
        return {
            "mem_total": total,
            "mem_available": avail,
            "swap_total": mi.get("SwapTotal", -1),
            "free_total": fr["total"],
            "free_available": fr["available"],
            "totals_agree": fr["total"] == total,
            "available_le_total": 0 <= avail <= total,
        }

    @reg.operation(
        "list_processes",
        description="Process table via ps (PID, PPID, state, nice and command name only; no arguments)",
        outputs={
            "process_count": int,
            "own_pid_listed": bool,
            "pid1_comm": str,
            "states": list,
            "parent_of_ps_is_me": bool,
        },
        **ro,
    )
    def list_processes(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        text = _ok(ctx.run(["ps", "-eo", "pid=,ppid=,stat=,ni=,comm="]), "ps")
        rows = [ln.split(None, 4) for ln in text.splitlines() if ln.strip()]
        me = os.getpid()
        pids = {int(r[0]): r for r in rows if len(r) == 5 and r[0].isdigit()}
        ps_rows = [r for r in pids.values() if r[4] == "ps"]
        return {
            "process_count": len(pids),
            "own_pid_listed": me in pids,
            "pid1_comm": pids[1][4] if 1 in pids else "",
            "states": sorted({r[2][0] for r in pids.values()}),
            "parent_of_ps_is_me": any(int(r[1]) == me for r in ps_rows),
        }

    @reg.operation(
        "read_uptime",
        description="System uptime and load averages from /proc and `uptime`",
        outputs={"uptime_seconds": int, "uptime_text": str, "load_averages": list, "uptime_cmd_ok": bool},
        requires={"proc_fs"},
        **ro,
    )
    def read_uptime(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        seconds = float(_read(ctx, "/proc/uptime").split()[0])
        loads = [float(x) for x in _read(ctx, "/proc/loadavg").split()[:3]]
        res = ctx.run(["uptime", "-p"])
        return {
            "uptime_seconds": int(seconds),
            "uptime_text": res.text().strip() if res.ok else "",
            "load_averages": loads,
            "uptime_cmd_ok": res.ok and res.text().startswith("up "),
        }

    @reg.operation(
        "discover_devices",
        description="Block devices (lsblk) plus PCI/USB devices from /sys (lspci/lsusb availability recorded)",
        outputs={
            "block_devices": int,
            "disks": list,
            "pci_devices": int,
            "usb_devices": int,
            "lspci_installed": bool,
            "lsusb_installed": bool,
            "virtualised_storage": bool,
        },
        **ro,
    )
    def discover_devices(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        import shutil

        data = json.loads(_ok(ctx.run(["lsblk", "-J", "-b", "-d", "-o", "NAME,TYPE,SIZE,RO,MODEL"]), "lsblk"))
        devs = [d for d in data.get("blockdevices", []) if isinstance(d, dict)]
        disks = sorted(f"{d.get('name')}:{d.get('type')}" for d in devs)
        models = " ".join(str(d.get("model") or "") for d in devs).lower()

        def count(rel: str) -> int:
            path = ctx.host_path(rel)
            return len(list(path.iterdir())) if path.is_dir() else 0

        return {
            "block_devices": len(devs),
            "disks": disks,
            "pci_devices": count("/sys/bus/pci/devices"),
            "usb_devices": count("/sys/bus/usb/devices"),
            "lspci_installed": shutil.which("lspci", path=SAFE_PATH) is not None,
            "lsusb_installed": shutil.which("lsusb", path=SAFE_PATH) is not None,
            "virtualised_storage": "virtual" in models or any(d.get("name", "").startswith("vd") for d in devs),
        }

    @reg.operation(
        "inspect_network_interfaces",
        description="Network interfaces from /sys/class/net and IPv4/IPv6 address counts by scope from "
        "/proc/net (no subprocess; addresses and MACs are counted, never recorded)",
        outputs={
            "interfaces": list, "interface_count": int, "loopback_up": bool,
            "ipv4_local_count": int, "ipv4_loopback": bool,
            "ipv6_enabled": bool, "ipv6_address_count": int, "ipv6_loopback": bool,
            "ipv6_link_local_count": int, "ipv6_global_count": int,
        },
        **ro,
    )  # fmt: skip
    def inspect_network_interfaces(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        net = ctx.host_path("/sys/class/net")
        if not net.is_dir():
            raise OperationError("/sys/class/net is not available")
        names = sorted(e.name for e in net.iterdir())[:64]
        if not names:
            raise OperationError("no network interface found in /sys/class/net")
        lo_state = net / "lo" / "operstate"
        # IPv4: local host routes in the kernel's FIB ("/32 host LOCAL" follows each local address).
        trie = _read(ctx, "/proc/net/fib_trie").splitlines()
        local4 = {trie[i - 1].split()[-1] for i, ln in enumerate(trie) if "/32 host LOCAL" in ln and i > 0}
        # IPv6: /proc/net/if_inet6 rows are "address ifindex prefixlen scope flags name"; absent = disabled.
        inet6 = ctx.host_path("/proc/net/if_inet6")
        rows = [ln.split() for ln in _read(ctx, "/proc/net/if_inet6").splitlines()] if inet6.exists() else []
        rows = [r for r in rows if len(r) == 6]
        scopes = [r[3] for r in rows]
        return {
            "interfaces": names,
            "interface_count": len(names),
            # lo reports "unknown" rather than "up" on Linux; any state other than "down" means usable
            "loopback_up": lo_state.is_file() and lo_state.read_text().strip() != "down",
            "ipv4_local_count": len(local4),
            "ipv4_loopback": "127.0.0.1" in local4,
            "ipv6_enabled": inet6.exists(),
            "ipv6_address_count": len(rows),
            "ipv6_loopback": any(r[0] == "0" * 31 + "1" for r in rows),
            "ipv6_link_local_count": scopes.count("20"),
            "ipv6_global_count": scopes.count("00"),
        }

    @reg.operation(
        "inspect_hostname",
        description="Host name consistency from /proc/sys/kernel/hostname, /etc/hostname and /etc/hosts "
        "(read-only; the name itself is never recorded, only its properties)",
        outputs={
            "hostname_set": bool, "hostname_length": int, "hostname_valid": bool, "fully_qualified": bool,
            "etc_hostname_present": bool, "matches_etc_hostname": bool, "listed_in_etc_hosts": bool,
        },
        **ro,
    )  # fmt: skip
    def inspect_hostname(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        name = _read(ctx, "/proc/sys/kernel/hostname", 256).strip()
        etc = ctx.host_path("/etc/hostname")
        etc_name = _read(ctx, "/etc/hostname", 256).strip() if etc.is_file() else ""
        hosts = ctx.host_path("/etc/hosts")
        listed = False
        if name and hosts.is_file():
            for line in _read(ctx, "/etc/hosts").splitlines():
                fields = line.split("#", 1)[0].split()
                if len(fields) > 1 and any(f.lower() == name.lower() for f in fields[1:]):
                    listed = True
                    break
        label = r"[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
        return {
            "hostname_set": bool(name) and name != "(none)",
            "hostname_length": len(name),
            "hostname_valid": len(name) <= 253 and re.fullmatch(rf"{label}(\.{label})*", name) is not None,
            "fully_qualified": "." in name,
            "etc_hostname_present": bool(etc_name),
            "matches_etc_hostname": bool(etc_name) and etc_name.lower() == name.lower(),
            "listed_in_etc_hosts": listed,
        }

    @reg.operation(
        "inspect_environment",
        description="Environment variable inheritance: a child sees exactly the variables it is given",
        outputs={
            "child_variables": list,
            "child_has_demo": bool,
            "child_demo_value": str,
            "child_path_is_fixed": bool,
            "child_has_home": bool,
            "parent_variable_count": int,
            "parent_has_path": bool,
            "parent_has_home": bool,
        },
        **ro,
    )
    def inspect_environment(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        budget = ctx.remaining()
        res = ctx.executor.run(["printenv"], timeout=budget, extra_env={"LF_DEMO_GREETING": DEMO_VALUE})
        ctx.exec_log.append(res)
        child = dict(ln.split("=", 1) for ln in _ok(res, "printenv").splitlines() if "=" in ln)
        return {
            "child_variables": sorted(child),  # names only
            "child_has_demo": "LF_DEMO_GREETING" in child,
            "child_demo_value": child.get("LF_DEMO_GREETING", ""),
            "child_path_is_fixed": child.get("PATH") == SAFE_PATH,
            "child_has_home": "HOME" in child,
            "parent_variable_count": len(os.environ),
            "parent_has_path": "PATH" in os.environ,
            "parent_has_home": "HOME" in os.environ,
        }

    @reg.operation(
        "inspect_directory_layout",
        description="Filesystem Hierarchy Standard directories: present, missing, and merged-/usr symlinks",
        outputs={
            "present": list,
            "missing": list,
            "symlinked": list,
            "proc_is_procfs": bool,
            "sys_is_sysfs": bool,
            "tmp_sticky": bool,
        },
        **ro,
    )
    def inspect_directory_layout(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        present, missing, linked = [], [], []
        for d in STANDARD_DIRS:
            path = ctx.host_path(d)
            if path.is_symlink():
                linked.append(f"{d}->{os.readlink(path)}")
                present.append(d)
            elif path.is_dir():
                present.append(d)
            else:
                missing.append(d)
        mounts = _read(ctx, "/proc/self/mounts")
        fstypes = {f[1]: f[2] for f in (ln.split() for ln in mounts.splitlines()) if len(f) >= 3}
        tmp = ctx.host_path("/tmp")  # noqa: S108 - stat only
        return {
            "present": present,
            "missing": missing,
            "symlinked": linked,
            "proc_is_procfs": fstypes.get("/proc") == "proc",
            "sys_is_sysfs": fstypes.get("/sys") == "sysfs",
            "tmp_sticky": tmp.is_dir() and bool(tmp.stat().st_mode & 0o1000),
        }

    @reg.operation(
        "package_inventory",
        description="Installed package inventory via dpkg-query and apt-cache policy (read-only queries)",
        outputs={
            "manager": str,
            "installed_count": int,
            "bash_version": str,
            "coreutils_version": str,
            "apt_installed": str,
            "apt_candidate": str,
            "dpkg_matches_apt": bool,
        },
        default_timeout=30.0,
        max_timeout=60.0,
        backends={"native"},
        side_effect="read_only",
    )
    def package_inventory(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        text = _ok(ctx.run(["dpkg-query", "-W", "-f", "${Package}\t${Version}\t${db:Status-Abbrev}\n"]), "dpkg-query")
        installed = {}
        for ln in text.splitlines():
            parts = ln.split("\t")
            if len(parts) == 3 and parts[2].startswith("ii"):
                installed[parts[0].split(":")[0]] = parts[1]
        pol = _ok(ctx.run(["apt-cache", "policy", "bash"]), "apt-cache policy")
        inst = re.search(r"Installed:\s*(\S+)", pol)
        cand = re.search(r"Candidate:\s*(\S+)", pol)
        apt_installed = inst.group(1) if inst else ""
        return {
            "manager": "dpkg/apt",
            "installed_count": len(installed),
            "bash_version": installed.get("bash", ""),
            "coreutils_version": installed.get("coreutils", ""),
            "apt_installed": apt_installed,
            "apt_candidate": cand.group(1) if cand else "",
            "dpkg_matches_apt": apt_installed == installed.get("bash"),
        }

    @reg.operation(
        "logged_in_users",
        description="Login sessions from utmp via `who` (counts only; names are never published)",
        outputs={"sessions": int, "distinct_users": int, "current_user_logged_in": bool, "who_ok": bool},
        **ro,
    )
    def logged_in_users(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        res = ctx.run(["who"])
        rows = [ln.split()[0] for ln in res.text().splitlines() if ln.strip()]
        me = pwd.getpwuid(os.getuid()).pw_name
        return {
            "sessions": len(rows),
            "distinct_users": len(set(rows)),
            "current_user_logged_in": me in rows,
            "who_ok": res.ok,
        }

    class JournalParams(BaseModel):
        model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
        scope: Literal["system", "user"] = "user"

    @reg.operation(
        "journal_recent",
        description="Whether the systemd journal is readable and how many recent entries it returns",
        params=JournalParams,
        outputs={"scope": str, "accessible": bool, "entries": int, "detail": str},
        default_timeout=15.0,
        max_timeout=30.0,
        backends={"native"},
        side_effect="read_only",
    )
    def journal_recent(ctx: OpContext, p: JournalParams) -> dict[str, Any]:
        argv = ["journalctl", "--no-pager", "-q", "-n", "5", "-o", "short-iso"]
        if p.scope == "user":
            argv.insert(1, "--user")
        res = ctx.run(argv)
        lines = [ln for ln in res.text().splitlines() if ln.strip()]
        err = (res.text("stderr").strip().splitlines() or [""])[-1][:160]
        return {
            "scope": p.scope,
            "accessible": res.ok and bool(lines),
            "entries": len(lines) if res.ok else 0,
            "detail": "ok" if res.ok and lines else (err or f"exit {res.returncode}, no entries"),
        }

    @reg.operation(
        "disk_usage_root",
        description="Size, used and available bytes of the root filesystem via `df -B1`",
        outputs={
            "fstype": str,
            "size": int,
            "used": int,
            "available": int,
            "use_percent": int,
            "consistent": bool,
        },
        **ro,
    )
    def disk_usage_root(ctx: OpContext, p: BaseModel) -> dict[str, Any]:
        text = _ok(ctx.run(["df", "-B1", "--output=fstype,size,used,avail,pcent", "/"]), "df")
        rows = [ln.split() for ln in text.splitlines()[1:] if ln.strip()]
        if len(rows) != 1 or len(rows[0]) != 5:
            raise OperationError("unexpected df output")
        fstype, size, used, avail, pct = rows[0]
        size_i, used_i, avail_i = int(size), int(used), int(avail)
        return {
            "fstype": fstype,
            "size": size_i,
            "used": used_i,
            "available": avail_i,
            "use_percent": int(pct.rstrip("%")),
            "consistent": used_i + avail_i <= size_i and size_i > 0,
        }
