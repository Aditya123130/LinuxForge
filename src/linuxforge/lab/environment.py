"""``linuxforge lab up | down | status`` for the default lab (Compose project ``linuxforge``).

``up``    verify the rootless daemon; refuse if a lab is already up; check the locally built images;
          plan collision-free subnets and free 127.0.0.1 ports; generate per-lab credentials;
          ``docker compose create``; copy credentials into the created containers (no mounts);
          ``docker compose start``; wait until HTTPS (verified), SSH, the DB and DNS answer; record
          the state file. Any failure tears the lab down again.
``down``  ``docker compose down`` and then verify by label that no LinuxForge lab container or
          network remains (only resources carrying both ownership labels are ever removed);
          delete the lab state directory (only when it carries the LinuxForge marker).

Everything runs through the bounded executor with argv built here, in the rootless context only.
"""

from __future__ import annotations

import hashlib
import io
import ipaddress
import json
import os
import shutil
import tarfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from linuxforge.backends.docker import CONTEXT, DockerBackend, docker_env
from linuxforge.core.errors import OperationError, SafetyViolation
from linuxforge.core.executor import BoundedExecutor, ExecResult
from linuxforge.core.workspace import default_state_dir
from linuxforge.evidence.writer import new_run_id, utc_now
from linuxforge.lab import clients, pki
from linuxforge.lab.plan import LabPlan, choose_ports, host_routes, make_plan

PROJECT = "linuxforge"
OWNED = "io.linuxforge.owned=true"
LAB_LABEL = "io.linuxforge.lab=default"
SERVICES = ("db", "dns", "web", "ssh", "client")
IMAGES = {s: f"linuxforge/lab-{s}:1.0" for s in SERVICES}
MARKER = ".linuxforge-lab"
STATE_FILE = "lab.json"
COPY_IN: dict[str, tuple[str, ...]] = {  # service -> credential files copied to /run/lab-in/
    "web": ("server.crt", "server.key", "db_app_password"),
    "db": ("db_app_password",),
    "ssh": ("ssh_host_ed25519_key", "authorized_key"),
}


def lab_dir() -> Path:
    return default_state_dir() / "lab"


def compose_file() -> Path:
    pkg = Path(__file__).resolve().parent.parent / "_laboratories" / "compose.yaml"
    if pkg.is_file():
        return pkg
    return Path(__file__).resolve().parents[3] / "laboratories" / "compose.yaml"


def container_name(service: str) -> str:
    if service not in SERVICES:
        raise SafetyViolation(f"unknown lab service {service!r}")
    return f"{PROJECT}-{service}-1"


class Lab:
    def __init__(self, executor: BoundedExecutor | None = None) -> None:
        self.ex = executor or BoundedExecutor()
        self.backend = DockerBackend("lab", self.ex)

    # ------------------------------------------------------------------ plumbing
    def _docker(self, *args: str, timeout: float = 60, env: dict[str, str] | None = None) -> ExecResult:
        full_env = {**docker_env(), **(env or {})}
        return self.ex.run(["docker", "--context", CONTEXT, *args], timeout=timeout, extra_env=full_env)

    def _compose(self, *args: str, env: dict[str, str], timeout: float = 120) -> ExecResult:
        return self._docker("compose", "-f", str(compose_file()), "-p", PROJECT, *args, timeout=timeout, env=env)

    @staticmethod
    def _need(res: ExecResult, what: str) -> str:
        if not res.ok:
            msg = (res.text("stderr").strip().splitlines() or [f"exit {res.returncode}"])[-1][:300]
            raise OperationError(f"{what} failed: {msg}")
        return res.text()

    def owned_containers(self) -> list[dict[str, str]]:
        out = self._need(
            self._docker("ps", "--all", "--no-trunc", "--filter", f"label={OWNED}", "--filter", f"label={LAB_LABEL}",
                         "--format", "{{json .}}"),
            "docker ps",
        )  # fmt: skip
        rows = [json.loads(line) for line in out.splitlines() if line.strip()]
        return [{"id": r["ID"], "name": r["Names"], "state": r["State"], "labels": r.get("Labels", "")} for r in rows]

    def owned_networks(self) -> list[dict[str, str]]:
        out = self._need(
            self._docker("network", "ls", "--no-trunc", "--filter", f"label={OWNED}", "--filter", f"label={LAB_LABEL}",
                         "--format", "{{json .}}"),
            "docker network ls",
        )  # fmt: skip
        rows = [json.loads(line) for line in out.splitlines() if line.strip()]
        return [{"id": r["ID"], "name": r["Name"], "labels": r.get("Labels", "")} for r in rows]

    def docker_subnets(self) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
        ids = self._need(self._docker("network", "ls", "-q", "--no-trunc"), "docker network ls").split()
        if not ids:
            return []
        out = self._need(self._docker("network", "inspect", "--format", "{{json .IPAM.Config}}", *ids), "inspect")
        nets: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
        for line in out.splitlines():
            for cfg in json.loads(line or "null") or []:
                if cfg.get("Subnet"):
                    nets.append(ipaddress.ip_network(cfg["Subnet"], strict=False))
        return nets

    def load_state(self) -> dict[str, Any] | None:
        f = lab_dir() / STATE_FILE
        if f.is_symlink() or not f.is_file():
            return None
        data: dict[str, Any] = json.loads(f.read_text())
        return data

    def plan_from_state(self, state: dict[str, Any]) -> LabPlan:
        return LabPlan(**state["plan"])

    def exec_in(self, service: str, argv: list[str], timeout: float = 20) -> ExecResult:
        """argv (built in code by operation handlers) inside a running lab container."""
        if not argv or len(argv) > 32:
            raise SafetyViolation("exec argv must have 1..32 entries")
        return self._docker("exec", container_name(service), *argv, timeout=timeout)

    # ------------------------------------------------------------------ up
    def up(self, timeout: float = 180) -> dict[str, Any]:
        self.torn_down = False  # set only when a partial lab was created and removed again (D7-DEF-002)
        self.backend.verify_rootless()
        if self.owned_containers() or self.owned_networks():
            raise OperationError("a LinuxForge lab is already up (run `linuxforge lab down` first)")
        missing = [img for img in IMAGES.values() if not self._docker("image", "inspect", img, timeout=20).ok]
        if missing:
            raise OperationError(f"lab images not built: {', '.join(missing)} (run `make lab-images`)")
        plan = make_plan([*host_routes(), *self.docker_subnets()], choose_ports(3))
        root = self._fresh_lab_dir()
        lab_id = new_run_id()
        env = plan.compose_env()
        try:
            creds = pki.generate(root, lab_id, self.ex)
            pki.write_known_hosts(creds, plan.ssh_port)
            self._need(self._compose("create", "--no-build", "--pull", "never", env=env, timeout=120), "compose create")
            for service, names in COPY_IN.items():
                self._copy_in(service, {n: creds.path(n).read_bytes() for n in names})
            self._need(self._compose("start", env=env, timeout=180), "compose start")
            ready = self._wait_ready(plan, creds, timeout)
        except BaseException:
            logs = self._compose("logs", "--no-color", "--tail", "20", env=env, timeout=30)
            self._last_logs = logs.text()[-4000:]
            self.down()
            self.torn_down = True
            raise
        state = {
            "lab_id": lab_id,
            "started_at": utc_now(),
            "project": PROJECT,
            "plan": plan.to_dict(),
            "compose_sha256": hashlib.sha256(compose_file().read_bytes()).hexdigest(),
            "images": {s: self._image_id(img) for s, img in IMAGES.items()},
            "ready": ready,
        }
        (root / STATE_FILE).write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
        return state

    def _copy_in(self, service: str, files: dict[str, bytes]) -> None:
        """Copy credentials into a created container as root-owned 0600 files (tar stream on stdin).

        A plain ``docker cp`` keeps the host uid, which the capability-less container root could not
        read; the tar headers set uid/gid 0 explicitly. Nothing is bind-mounted.
        """
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for name, data in sorted(files.items()):
                info = tarfile.TarInfo(name)
                info.size, info.mode, info.uid, info.gid, info.mtime = len(data), 0o600, 0, 0, int(time.time())
                tar.addfile(info, io.BytesIO(data))
        res = self.ex.run(
            ["docker", "--context", CONTEXT, "cp", "-", f"{container_name(service)}:/run/lab-in/"],
            timeout=60, extra_env=docker_env(), stdin_data=buf.getvalue(),
        )  # fmt: skip
        self._need(res, f"copy credentials into {service}")

    def _image_id(self, image: str) -> str:
        return self._need(self._docker("image", "inspect", "--format", "{{.Id}}", image), "image inspect").strip()

    def _fresh_lab_dir(self) -> Path:
        root = lab_dir()
        if root.is_symlink():
            raise SafetyViolation(f"{root} is a symlink; refused")
        if root.exists():
            if not (root / MARKER).is_file():
                raise SafetyViolation(f"{root} exists but is not a LinuxForge lab directory; refused")
            shutil.rmtree(root)  # stale state from a lab that is no longer running (checked above)
        root.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.mkdir(root, 0o700)
        (root / MARKER).write_text("LinuxForge lab state; removed by `linuxforge lab down`\n")
        return root

    def _wait_ready(self, plan: LabPlan, creds: pki.LabPki, timeout: float) -> dict[str, float]:
        deadline = time.monotonic() + timeout
        start = time.monotonic()
        ready: dict[str, float] = {}
        checks: dict[str, Callable[[], bool]] = {
            "db": lambda: self._health("db") == "healthy",
            "https": lambda: clients.https_request(plan.https_port, creds.path("ca.crt"), "/", timeout=5).status == 200,
            "registry": lambda: (
                clients.https_request(plan.https_port, creds.path("ca.crt"), "/registry.php", timeout=5).status == 200
            ),
            "ssh": lambda: (
                clients.ssh_run(
                    self.ex, plan.ssh_port, creds.path("lab_client_ed25519"), creds.path("known_hosts"), "whoami"
                ).ok
            ),
            "dns": lambda: (
                self.exec_in("client", ["dig", "+short", "+time=2", "+tries=1", "web.lab.linuxforge.test"])
                .text()
                .strip()
                == plan.web_ip
            ),
        }
        while time.monotonic() < deadline:
            exited = [c["name"] for c in self.owned_containers() if c["state"] not in ("running", "created")]
            if exited:
                raise OperationError(f"lab container(s) stopped during start: {', '.join(sorted(exited))}")
            for name, probe in checks.items():
                if name in ready:
                    continue
                try:
                    if probe():
                        ready[name] = round(time.monotonic() - start, 2)
                except (OSError, OperationError):
                    pass
            if len(ready) == len(checks):
                return ready
            time.sleep(1)
        raise OperationError(f"lab did not become ready within {timeout:.0f}s (ready: {sorted(ready)})")

    def _health(self, service: str) -> str:
        res = self._docker("inspect", "--format", "{{.State.Health.Status}}", container_name(service), timeout=15)
        return res.text().strip() if res.ok else ""

    # ------------------------------------------------------------------ down
    def down(self) -> dict[str, Any]:
        state = self.load_state()
        # without a state file, structurally valid placeholders satisfy interpolation; `down` acts on the
        # project name and labels only
        env = (self.plan_from_state(state) if state else PLACEHOLDER_PLAN).compose_env()
        res = self._compose("down", "--remove-orphans", "--timeout", "10", env=env, timeout=180)
        removed_by_label: list[str] = []
        for c in self.owned_containers():  # anything compose did not remove (e.g. state file lost)
            if _both_labels(c["labels"]) and self._docker("rm", "--force", c["id"], timeout=60).ok:
                removed_by_label.append(c["name"])
        for n in self.owned_networks():
            if _both_labels(n["labels"]) and self._docker("network", "rm", n["id"], timeout=60).ok:
                removed_by_label.append(n["name"])
        remaining = [c["name"] for c in self.owned_containers()] + [n["name"] for n in self.owned_networks()]
        root = lab_dir()
        state_removed = False
        if root.is_dir() and not root.is_symlink() and (root / MARKER).is_file():
            shutil.rmtree(root)
            state_removed = True
        return {
            "compose_down_ok": res.ok,
            "removed_by_label": removed_by_label,
            "remaining": remaining,
            "state_removed": state_removed or not root.exists(),
            "verified": not remaining and not root.exists(),
        }

    # ------------------------------------------------------------------ status
    def status(self) -> dict[str, Any]:
        state = self.load_state()
        containers = self.owned_containers()
        running = sorted(c["name"] for c in containers if c["state"] == "running")
        expected = sorted(container_name(s) for s in SERVICES)
        return {
            "up": bool(state) and running == expected,
            "state": state,
            "containers": containers,
            "networks": self.owned_networks(),
            "db_health": self._health("db") if containers else "",
        }

    def network_internal(self) -> dict[str, bool]:
        """``{"frontend": False, "backend": True}``: the Docker ``Internal`` flag of each owned lab network."""
        out: dict[str, bool] = {}
        for n in self.owned_networks():
            res = self._docker("network", "inspect", "--format", "{{.Internal}}", n["id"], timeout=15)
            out[n["name"].removeprefix(f"{PROJECT}_")] = self._need(res, "network inspect").strip() == "true"
        return out

    def port_bindings(self) -> list[dict[str, str]]:
        """Every published port of every owned lab container (HostIp must be 127.0.0.1)."""
        out: list[dict[str, str]] = []
        for c in self.owned_containers():
            res = self._docker("inspect", "--format", "{{json .HostConfig.PortBindings}}", c["id"], timeout=15)
            for cport, binds in (json.loads(self._need(res, "inspect") or "null") or {}).items():
                for b in binds or []:
                    out.append({"container": c["name"], "port": cport, "host_ip": b.get("HostIp", ""),
                                "host_port": b.get("HostPort", "")})  # fmt: skip
        return out


def _both_labels(labels: str) -> bool:
    """Double-check before deleting: both the ownership and the lab label must be present."""
    parts = labels.split(",")
    return OWNED in parts and LAB_LABEL in parts


PLACEHOLDER_PLAN = LabPlan(
    frontend_subnet="10.213.7.0/24", backend_subnet="10.213.8.0/24", db_ip="10.213.8.10", dns_ip="10.213.8.11",
    web_ip="10.213.8.12", ssh_ip="10.213.8.13", client_ip="10.213.8.20", http_port=18000, https_port=18001,
    ssh_port=18002,
)  # fmt: skip
