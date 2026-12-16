"""Read-only capability discovery (CORE-003, CORE-005, CORE-018; `linuxforge doctor`).

Every probe is read-only: no installs, no service changes, no context switching, no privilege
escalation. Each check states *what kind* of fact it established:

  installed   an executable/file exists
  accessible  this process can actually use it (e.g. opened the device, reached the API)
  supported   the kernel/daemon reports the feature
  configured  a setting is in effect (e.g. cgroup delegation)
  verified    behaviour was exercised (doctor never claims this; tests and experiments do)

and its state: ``available``, ``unavailable``, ``limited`` or ``unknown``.
"""

from __future__ import annotations

import contextlib
import gzip
import json
import os
import platform
import shutil
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from linuxforge import __version__
from linuxforge.core.executor import DEFAULT_ALLOWED_PROGRAMS, SAFE_PATH, BoundedExecutor

Kind = Literal["installed", "accessible", "supported", "configured", "verified"]
State = Literal["available", "unavailable", "limited", "unknown"]

ROOTLESS_CONTEXT = "rootless"


@dataclass(frozen=True)
class Check:
    name: str
    kind: Kind
    state: State
    detail: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


# ------------------------------------------------------------------------- SELinux (PH0-DEF-001)
def selinux_report(
    fs: Path = Path("/sys/fs/selinux"),
    mounts: Path = Path("/proc/self/mounts"),
    kconfig: Path = Path("/proc/config.gz"),
    lsm: Path = Path("/sys/kernel/security/lsm"),
) -> dict[str, str]:
    """Six separate SELinux facts; same semantics as docs/history/phase0/env_probe.sh revision 2.

    The existence of the mount-point directory is never treated as evidence of a mount.
    """
    out = {
        "kernel_support": "unknown",
        "lsm_active": "unknown",
        "fs_directory": "absent",
        "fs_mounted": "unknown",
        "status": "unknown",
        "mode": "unknown",
    }
    try:
        raw = gzip.decompress(kconfig.read_bytes()) if kconfig.suffix == ".gz" else kconfig.read_bytes()
        text = raw.decode("utf-8", "replace")
        if text:
            out["kernel_support"] = "yes" if "\nCONFIG_SECURITY_SELINUX=y" in "\n" + text else "no"
    except (OSError, EOFError, gzip.BadGzipFile):
        pass
    with contextlib.suppress(OSError):
        out["lsm_active"] = "yes" if "selinux" in lsm.read_text().strip().split(",") else "no"
    if fs.is_dir():
        try:
            out["fs_directory"] = "present-populated" if any(fs.iterdir()) else "present-empty"
        except OSError:
            out["fs_directory"] = "present-empty"
    try:
        mounted = any(
            len(parts) >= 3 and parts[1] == str(fs) and parts[2] == "selinuxfs"
            for parts in (line.split() for line in mounts.read_text().splitlines())
        )
        out["fs_mounted"] = "yes" if mounted else "no"
    except OSError:
        pass
    if out["fs_mounted"] == "yes":
        out["status"] = "enabled"
        try:
            out["mode"] = {"1": "enforcing", "0": "permissive"}.get((fs / "enforce").read_text().strip(), "unknown")
        except OSError:
            out["mode"] = "unknown"
    elif out["fs_mounted"] == "no":
        out["status"], out["mode"] = "disabled", "not-applicable"
    return out


# ------------------------------------------------------------------------- helpers
def read_os_release(root: Path = Path("/")) -> dict[str, str]:
    from linuxforge.operations.system import parse_os_release  # local import avoids a cycle

    for candidate in ("etc/os-release", "usr/lib/os-release"):
        p = root / candidate
        if p.is_file():
            return parse_os_release(p.read_text(encoding="utf-8", errors="replace"))[0]
    return {}


def _str_list(value: object) -> list[str]:
    return [str(v) for v in value] if isinstance(value, list) else []


def _docker_json(executor: BoundedExecutor, args: list[str]) -> tuple[dict[str, object] | None, str]:
    from linuxforge.backends.docker import docker_env

    try:
        res = executor.run(["docker", *args], timeout=10, extra_env=docker_env())
    except (FileNotFoundError, OSError) as exc:
        return None, str(exc)
    if not res.ok:
        return None, (res.text("stderr").strip().splitlines() or ["unreachable"])[-1][:160]
    try:
        data = json.loads(res.text())
        return (data if isinstance(data, dict) else None), ""
    except json.JSONDecodeError:
        return None, "unparseable docker output"


def docker_status(executor: BoundedExecutor) -> dict[str, object]:
    """Rootless Docker facts via the explicit ``rootless`` context (never the default context)."""
    info: dict[str, object] = {"cli": shutil.which("docker", path="/usr/bin:/bin") is not None}
    if not info["cli"]:
        return info
    ctx, err = _docker_json(executor, ["context", "inspect", "--format", "{{json .}}", ROOTLESS_CONTEXT])
    if ctx is None:
        info["context_error"] = err
        return info
    endpoints = ctx.get("Endpoints", {})
    host = endpoints.get("docker", {}).get("Host", "") if isinstance(endpoints, dict) else ""
    info["context_endpoint"] = host
    from linuxforge.backends.docker import docker_env, expected_endpoint

    info["context_is_rootless_socket"] = host == expected_endpoint()
    if host != expected_endpoint():
        info["daemon_error"] = f"context endpoint {host!r} is not this user's rootless socket; not probed"
        return info
    data, err = _docker_json(executor, ["--context", ROOTLESS_CONTEXT, "info", "--format", "{{json .}}"])
    if data is None:
        info["daemon_error"] = err
        return info
    sec = _str_list(data.get("SecurityOptions"))
    info.update(
        reachable=True,
        server_version=data.get("ServerVersion"),
        rootless=any("name=rootless" in s for s in sec),
        security_options=sec,
        cgroup_version=data.get("CgroupVersion"),
        cgroup_driver=data.get("CgroupDriver"),
        storage_driver=data.get("Driver"),
        warnings=_str_list(data.get("Warnings")),
        memory_limit=bool(data.get("MemoryLimit")),
        cpu_cfs=bool(data.get("CpuCfsQuota")),
        pids_limit=bool(data.get("PidsLimit")),
    )
    compose = executor.run(
        ["docker", "--context", ROOTLESS_CONTEXT, "compose", "version", "--short"],
        timeout=10,
        extra_env=docker_env(),
    )
    info["compose_version"] = compose.text().strip() if compose.ok else None
    return info


def lab_image_check(executor: BoundedExecutor) -> Check:
    """Is the pinned lab image present in the rootless daemon? (Never pulls or builds.)"""
    from linuxforge.backends.docker import LAB_IMAGE, docker_env

    res = executor.run(
        ["docker", "--context", ROOTLESS_CONTEXT, "image", "inspect", "--format", "{{.Id}}", LAB_IMAGE],
        timeout=15,
        extra_env=docker_env(),
    )
    if res.ok:
        return Check("docker_lab_image", "installed", "available", f"{LAB_IMAGE} {res.text().strip()[:19]}")
    return Check("docker_lab_image", "installed", "unavailable", f"{LAB_IMAGE} not built (make lab-image)")


def lab_running_check(executor: BoundedExecutor) -> Check:
    """Is the default Compose lab up (state file + all five services running)? Read-only."""
    from linuxforge.lab.environment import Lab

    try:
        st = Lab(executor).status()
    except Exception as exc:  # doctor reports, never raises
        return Check("lab_running", "configured", "unknown", f"{type(exc).__name__}: {exc}"[:200])
    running = sorted(c["name"] for c in st["containers"] if c["state"] == "running")
    if st["up"]:
        return Check("lab_running", "configured", "available", f"default lab up ({len(running)} services)")
    detail = "not up (linuxforge lab up)" if not st["containers"] else f"incomplete: running={running}"
    return Check("lab_running", "configured", "unavailable", detail)


# ------------------------------------------------------------------------- doctor
# CORE-004 package discovery: which package manager this host uses and which allowlisted programs exist.
# Discovery only looks programs up on the executor's fixed search path; it never runs a package manager.
PACKAGE_MANAGERS = (("dpkg-query", "dpkg/apt"), ("rpm", "rpm/dnf"), ("apk", "apk"), ("pacman", "pacman"))
# Programs native experiments need; the rest of the allowlist serves the Docker, lab and VM backends.
NATIVE_PROGRAMS = ("uname", "id", "lscpu", "free", "ps", "uptime", "df", "du", "find", "grep", "sha256sum",
                   "stat", "tar", "printenv", "sleep", "nice", "nc")  # fmt: skip


@dataclass(frozen=True)
class PackageDiscovery:
    package_managers: list[str]
    programs_present: list[str]
    programs_missing: list[str]
    native_missing: list[str]


def discover_packages(search_path: str = SAFE_PATH) -> PackageDiscovery:
    """Package manager(s) and allowlisted programs present on ``search_path`` (no command is run)."""
    programs = {name: shutil.which(name, path=search_path) for name in sorted(DEFAULT_ALLOWED_PROGRAMS)}
    return PackageDiscovery(
        package_managers=[label for prog, label in PACKAGE_MANAGERS if shutil.which(prog, path=search_path)],
        programs_present=[n for n, path in programs.items() if path],
        programs_missing=[n for n, path in programs.items() if not path],
        native_missing=[n for n in NATIVE_PROGRAMS if not programs.get(n)],
    )


def package_checks(search_path: str = SAFE_PATH) -> list[Check]:
    d = discover_packages(search_path)
    total = len(DEFAULT_ALLOWED_PROGRAMS)
    return [
        Check("package_manager", "installed", "available" if d.package_managers else "unavailable",
              ", ".join(d.package_managers) or "no known package manager on the search path"),
        Check("native_programs", "installed", "limited" if d.native_missing else "available",
              ("missing: " + ", ".join(d.native_missing)) if d.native_missing
              else f"all {len(NATIVE_PROGRAMS)} programs used by native experiments found"),
        Check("allowlisted_programs", "installed", "limited" if d.programs_missing else "available",
              f"{total - len(d.programs_missing)}/{total} found"
              + (f"; missing: {', '.join(d.programs_missing)}" if d.programs_missing else "")),
    ]  # fmt: skip


def doctor(executor: BoundedExecutor | None = None, include_docker: bool = True) -> list[Check]:
    ex = executor or BoundedExecutor()
    checks: list[Check] = []
    add = checks.append
    is_linux = sys.platform.startswith("linux")
    add(Check("linux", "supported", "available" if is_linux else "unavailable", platform.system()))
    osr = read_os_release()
    add(
        Check(
            "os_release",
            "installed",
            "available" if osr else "unavailable",
            f"{osr.get('PRETTY_NAME', 'unknown')} (ID={osr.get('ID', '?')})" if osr else "no os-release file",
        )
    )
    u = os.uname()
    add(Check("kernel", "supported", "available", f"{u.sysname} {u.release}"))
    add(Check("architecture", "supported", "available", u.machine))
    add(
        Check(
            "python",
            "supported",
            "available" if sys.version_info >= (3, 12) else "unavailable",
            f"{platform.python_implementation()} {platform.python_version()}; linuxforge {__version__}",
        )
    )
    root = os.geteuid() == 0
    add(
        Check(
            "non_root",
            "configured",
            "unavailable" if root else "available",
            "running as root: execution refused" if root else f"uid {os.getuid()}",
        )
    )
    add(
        Check(
            "proc_fs",
            "accessible",
            "available" if Path("/proc/self/status").is_file() else "unavailable",
            "/proc",
        )
    )
    from linuxforge.backends import native

    native_ok, native_detail = native.available()
    add(Check("native_backend", "accessible", "available" if native_ok else "unavailable", native_detail))
    uname = shutil.which("uname", path="/usr/bin:/bin")
    add(Check("uname_binary", "installed", "available" if uname else "unavailable", uname or "not found"))
    checks.extend(package_checks())
    try:
        ctrl = Path("/sys/fs/cgroup/cgroup.controllers").read_text().split()
        add(Check("cgroup_v2", "supported", "available", "controllers: " + " ".join(ctrl)))
    except OSError:
        add(Check("cgroup_v2", "supported", "unavailable", "no unified cgroup hierarchy"))
    uid = os.getuid()
    deleg = Path(f"/sys/fs/cgroup/user.slice/user-{uid}.slice/user@{uid}.service/cgroup.subtree_control")
    try:
        d = deleg.read_text().split()
        state: State = "available" if {"cpu", "memory", "pids"} <= set(d) else "limited"
        add(Check("cgroup_delegation", "configured", state, "user manager delegates: " + " ".join(d)))
    except OSError:
        add(Check("cgroup_delegation", "configured", "unavailable", "user systemd manager cgroup not found"))

    if include_docker:
        ds = docker_status(ex)
        if not ds.get("cli"):
            add(Check("docker_cli", "installed", "unavailable", "docker client not found"))
        else:
            add(Check("docker_cli", "installed", "available", "docker client present"))
            if "context_endpoint" not in ds:
                add(
                    Check(
                        "docker_rootless_context",
                        "configured",
                        "unavailable",
                        f"context {ROOTLESS_CONTEXT!r} missing: {ds.get('context_error', '')}",
                    )
                )
            else:
                add(Check("docker_rootless_context", "configured", "available", str(ds["context_endpoint"])))
            if ds.get("reachable"):
                add(Check("docker_daemon", "accessible", "available", f"server {ds.get('server_version')}"))
                add(
                    Check(
                        "docker_rootless",
                        "supported",
                        "available" if ds.get("rootless") else "unavailable",
                        "security options: "
                        + ", ".join(s.split(",")[0] for s in _str_list(ds.get("security_options"))),
                    )
                )
                add(
                    Check(
                        "docker_cgroup",
                        "supported",
                        "available" if ds.get("cgroup_version") == "2" else "limited",
                        f"cgroup v{ds.get('cgroup_version')} / {ds.get('cgroup_driver')}",
                    )
                )
                lim = [n for n in ("memory_limit", "cpu_cfs", "pids_limit") if ds.get(n)]
                add(
                    Check(
                        "docker_resource_limits",
                        "supported",
                        "available" if len(lim) == 3 else "limited",
                        "daemon reports: "
                        + (", ".join(lim) or "none")
                        + " (configuration support, not enforcement proof)",
                    )
                )
                io = [w for w in _str_list(ds.get("warnings")) if "io." in w or "cpuset" in w]
                if io:
                    add(Check("docker_io_throttling", "supported", "unavailable", "; ".join(io)))
                add(
                    Check(
                        "docker_compose",
                        "installed",
                        "available" if ds.get("compose_version") else "unavailable",
                        str(ds.get("compose_version") or "not found"),
                    )
                )
                add(lab_image_check(ex))
                add(lab_running_check(ex))
            elif "context_endpoint" in ds:
                add(
                    Check(
                        "docker_daemon",
                        "accessible",
                        "unavailable",
                        str(ds.get("daemon_error", "unreachable")),
                    )
                )

    qemu = shutil.which("qemu-system-x86_64", path="/usr/bin:/bin")
    add(Check("qemu", "installed", "available" if qemu else "unavailable", qemu or "not found"))
    kvm = Path("/dev/kvm")
    if not kvm.exists():
        add(Check("kvm_device", "installed", "unavailable", "/dev/kvm absent"))
    else:
        st = kvm.stat()
        try:
            import grp

            group = grp.getgrgid(st.st_gid).gr_name
        except (KeyError, ImportError):
            group = str(st.st_gid)
        add(
            Check(
                "kvm_device",
                "installed",
                "available" if group == "kvm" else "limited",
                f"/dev/kvm group={group} mode={oct(st.st_mode & 0o777)}",
            )
        )
        try:
            fd = os.open(kvm, os.O_RDWR | os.O_CLOEXEC)
            os.close(fd)
            add(Check("kvm", "accessible", "available", "opened /dev/kvm read-write (no VM started)"))
        except OSError as exc:
            add(Check("kvm", "accessible", "unavailable", f"cannot open /dev/kvm: {exc.strerror}"))
    se = selinux_report()
    add(
        Check(
            "selinux_enabled",
            "configured",
            "available" if se["status"] == "enabled" else "unavailable",
            ", ".join(f"{k}={v}" for k, v in se.items()),
        )
    )
    return checks


# Capability names that experiments may declare in `requires:`; each maps to a doctor check.
KNOWN_CAPABILITIES: dict[str, str] = {
    "linux": "linux",
    "os_release": "os_release",
    "proc_fs": "proc_fs",
    "uname_binary": "uname_binary",
    "non_root": "non_root",
    "docker_rootless": "docker_rootless",
    "docker_lab_image": "docker_lab_image",
    "lab_running": "lab_running",
    "kvm": "kvm",
    "selinux_enabled": "selinux_enabled",
}


def check_capabilities(names: set[str], probe: Callable[[], list[Check]] | None = None) -> list[Check]:
    """Evaluate only the named capabilities (Docker is probed only when asked for)."""
    unknown = names - set(KNOWN_CAPABILITIES)
    results = [Check(n, "configured", "unavailable", "unknown capability name") for n in sorted(unknown)]
    checks = (
        probe()
        if probe
        else doctor(include_docker=bool({"docker_rootless", "docker_lab_image", "lab_running"} & names))
    )
    by_name = {c.name: c for c in checks}
    for n in sorted(names - unknown):
        c = by_name.get(KNOWN_CAPABILITIES[n])
        results.append(c if c else Check(n, "configured", "unknown", "not probed"))
    return results
