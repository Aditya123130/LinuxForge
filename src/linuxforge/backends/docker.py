"""Rootless Docker backend (ADR-07, PCR-04; SAFE-03, SAFE-06, NEG-05).

Experiments reach it only through registered ``lab``-class operations (``operations/container.py``,
``ctr_bash_lab_run``), which build argv lists in code and run them in a per-run ``LabSession``.

Rules enforced here:
* only the explicit ``rootless`` context is used; its endpoint must be this user's rootless socket
  ``unix:///run/user/<uid>/docker.sock`` and the daemon must report ``name=rootless``. Anything
  else (the rootful ``/var/run/docker.sock``, a TCP endpoint, a missing context) is refused;
* every container is created with labels ``io.linuxforge.owned=true`` and
  ``io.linuxforge.run=<run-id>``, ``--network none`` by default, ``--cap-drop ALL``,
  ``no-new-privileges``, a pids limit, a memory limit and no host mounts;
* ``--privileged``, host namespaces, device and socket mounts cannot be expressed: options are
  built in code from typed fields, never passed through;
* images are limited to an allowlist of images already present (no implicit pull);
* cleanup removes only containers carrying the LinuxForge ownership label; no prune of any kind.
Known limitation: rootless Docker on this host has no io.max/io.weight or cpuset delegation;
block-I/O throttling is unsupported and is reported, not emulated.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from linuxforge.core.errors import OperationError, SafetyViolation
from linuxforge.core.executor import BoundedExecutor, ExecResult
from linuxforge.safety.guards import validate_plain_name

CONTEXT = "rootless"
OWNED_LABEL = "io.linuxforge.owned"
RUN_LABEL = "io.linuxforge.run"
LAB_IMAGE = "linuxforge/lab-base:1.0"  # built from laboratories/docker/lab-base (pinned base digest)
ALLOWED_IMAGES = frozenset({"alpine:latest", "hello-world:latest", LAB_IMAGE})
# Capability profiles are a closed set in code. "sysadmin" lets root *inside* the container manage
# its own users, groups, ownership and ACLs. Under rootless Docker these capabilities are confined
# to the user namespace of the container and grant nothing on the host.
CAP_PROFILES: dict[str, tuple[str, ...]] = {
    "minimal": (),
    "sysadmin": ("CHOWN", "DAC_OVERRIDE", "FOWNER", "SETUID", "SETGID"),
}
_MEM_RE = re.compile(r"^[1-9][0-9]{0,4}m$")


def docker_env() -> dict[str, str]:
    """The only environment handed to the docker CLI: where its contexts live. No DOCKER_HOST."""
    env = {"HOME": str(Path.home())}
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime:
        env["XDG_RUNTIME_DIR"] = runtime
    return env


def expected_endpoint(uid: int | None = None) -> str:
    return f"unix:///run/user/{os.getuid() if uid is None else uid}/docker.sock"


@dataclass(frozen=True)
class ContainerSpec:
    """Typed container request. There is deliberately no field for privileged mode, host
    namespaces, volumes, devices, free-form capabilities, or extra CLI options."""

    image: str
    command: tuple[str, ...]
    profile: str = "minimal"  # key of CAP_PROFILES; never a free-form capability list
    detach: bool = False
    init: bool = False  # docker's minimal init as PID 1: reaps orphaned/zombie processes
    memory: str = "64m"  # also used as memory-swap: no swap beyond the limit
    pids_limit: int = 64
    cpus: float | None = None
    network_none: bool = True
    read_only_rootfs: bool = True
    timeout: float = 60.0
    env: dict[str, str] = field(default_factory=dict)


@dataclass
class ContainerResult:
    name: str
    exit_code: int | None
    oom_killed: bool
    stdout: str
    stderr: str
    timed_out: bool
    inspect: dict[str, Any]


class DockerBackend:
    def __init__(self, run_id: str, executor: BoundedExecutor | None = None) -> None:
        self.run_id = validate_plain_name(run_id, "run id")
        self.executor = executor or BoundedExecutor()
        self._verified = False
        self._seq = 0

    # ------------------------------------------------------------------ plumbing
    def _docker(self, *args: str, timeout: float = 30.0, check: bool = True) -> ExecResult:
        res = self.executor.run(["docker", "--context", CONTEXT, *args], timeout=timeout, extra_env=docker_env())
        if check and not res.ok:
            msg = (res.text("stderr").strip().splitlines() or [f"exit {res.returncode}"])[-1][:200]
            raise OperationError(f"docker {args[0]} failed: {msg}")
        return res

    def verify_rootless(self) -> dict[str, Any]:
        """Refuse anything but this user's rootless daemon. Returns the facts that were checked."""
        res = self.executor.run(
            ["docker", "context", "inspect", "--format", "{{json .Endpoints.docker.Host}}", CONTEXT],
            timeout=10,
            extra_env=docker_env(),
        )
        if not res.ok:
            raise SafetyViolation(f"docker context {CONTEXT!r} is not configured; refusing to use another context")
        endpoint = json.loads(res.text() or '""')
        if endpoint != expected_endpoint():
            raise SafetyViolation(
                f"context {CONTEXT!r} points to {endpoint!r}, not this user's rootless socket; refused"
            )
        info = json.loads(self._docker("info", "--format", "{{json .SecurityOptions}}", timeout=15).text() or "[]")
        if not any("name=rootless" in str(s) for s in info or []):
            raise SafetyViolation("daemon behind the rootless context does not report rootless mode; refused")
        self._verified = True
        return {"context": CONTEXT, "endpoint": endpoint, "security_options": info}

    def _require_verified(self) -> None:
        if not self._verified:
            self.verify_rootless()

    # ------------------------------------------------------------------ containers
    def build_run_argv(self, spec: ContainerSpec, name: str) -> list[str]:
        if spec.image not in ALLOWED_IMAGES:
            raise SafetyViolation(f"image {spec.image!r} is not allowlisted")
        if not _MEM_RE.match(spec.memory):
            raise SafetyViolation("memory must look like '<1-99999>m'")
        if not (1 <= spec.pids_limit <= 4096):
            raise SafetyViolation("pids_limit must be within 1..4096")
        if spec.cpus is not None and not (0.01 <= spec.cpus <= 4):
            raise SafetyViolation("cpus must be within 0.01..4")
        if not spec.command or len(spec.command) > 32:
            raise SafetyViolation("command must have 1..32 argv entries")
        if spec.profile not in CAP_PROFILES:
            raise SafetyViolation(f"unknown capability profile {spec.profile!r}")
        argv = [
            "run",
            *(["--detach"] if spec.detach else []),
            *(["--init"] if spec.init else []),
            "--name",
            name,
            "--label",
            f"{OWNED_LABEL}=true",
            "--label",
            f"{RUN_LABEL}={self.run_id}",
            "--pull",
            "never",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            *[x for cap in CAP_PROFILES[spec.profile] for x in ("--cap-add", cap)],
            "--memory",
            spec.memory,
            "--memory-swap",
            spec.memory,
            "--pids-limit",
            str(spec.pids_limit),
        ]
        if spec.cpus is not None:
            argv += ["--cpus", f"{spec.cpus:g}"]
        if spec.network_none:
            argv += ["--network", "none"]
        if spec.read_only_rootfs:
            argv += ["--read-only", "--tmpfs", "/tmp:rw,size=16m,mode=1777"]  # noqa: S108 - tmpfs inside the container
        for k, v in sorted(spec.env.items()):
            if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,31}", k) or len(v) > 256 or "\x00" in v:
                raise SafetyViolation(f"invalid container environment entry {k!r}")
            argv += ["--env", f"{k}={v}"]
        argv += ["--", spec.image, *spec.command]
        return argv

    def run_container(self, spec: ContainerSpec) -> ContainerResult:
        """Run a labelled container to completion (not --rm, so its final state can be inspected)."""
        self._require_verified()
        self._seq += 1
        name = f"lf-{self.run_id.lower()}-{self._seq}"
        res = self.executor.run(
            ["docker", "--context", CONTEXT, *self.build_run_argv(spec, name)],
            timeout=spec.timeout,
            extra_env=docker_env(),
        )
        state: dict[str, Any] = {}
        insp = self._docker("inspect", "--format", "{{json .State}}", name, timeout=15, check=False)
        if insp.ok:
            state = json.loads(insp.text() or "{}")
        if res.timed_out:
            self._docker("rm", "--force", name, timeout=30, check=False)
        return ContainerResult(
            name=name,
            exit_code=state.get("ExitCode", res.returncode),
            oom_killed=bool(state.get("OOMKilled")),
            stdout=res.text(),
            stderr=res.text("stderr"),
            timed_out=res.timed_out,
            inspect=state,
        )

    def list_owned(self, run_id: str | None = None) -> list[dict[str, str]]:
        self._require_verified()
        # per-run containers only (they carry the run label); the Compose lab (``io.linuxforge.lab``)
        # is owned by `linuxforge lab down`, which also removes its networks and state (D3-DEF-001)
        filters = ["--filter", f"label={OWNED_LABEL}=true", "--filter", f"label={RUN_LABEL}"]
        if run_id:
            filters += ["--filter", f"label={RUN_LABEL}={validate_plain_name(run_id, 'run id')}"]
        res = self._docker("ps", "--all", "--no-trunc", *filters, "--format", "{{json .}}", timeout=20)
        rows = [json.loads(line) for line in res.text().splitlines() if line.strip()]
        return [
            {
                "id": r.get("ID", ""),
                "name": r.get("Names", ""),
                "labels": r.get("Labels", ""),
                "state": r.get("State", ""),
            }
            for r in rows
        ]

    def cleanup(self, run_id: str | None = None) -> dict[str, Any]:
        """Remove per-run containers (ownership + run label; optionally one run's only). No prune."""
        owned = self.list_owned(run_id)
        removed: list[str] = []
        failed: list[str] = []
        for c in owned:
            labels = c["labels"]
            parts = labels.split(",")
            if f"{OWNED_LABEL}=true" not in parts or not any(x.startswith(f"{RUN_LABEL}=") for x in parts):
                failed.append(f"{c['name']}: label check failed, left in place")
                continue
            r = self._docker("rm", "--force", c["id"], timeout=30, check=False)
            (removed if r.ok else failed).append(c["name"])
        remaining = self.list_owned(run_id)
        return {
            "removed": removed,
            "failed": failed,
            "remaining": [c["name"] for c in remaining],
            "verified": not remaining and not failed,
        }


USER_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,30}$")


class LabSession:
    """One long-lived, labelled lab container per run (class B experiments).

    Commands run inside it with ``docker exec`` as argv lists built by operation handlers; the
    container is the isolation boundary (no network, capability profile, memory/pids limits,
    no host mounts). ``close`` force-removes it and verifies that no container of the run remains.
    """

    def __init__(self, backend: DockerBackend, *, profile: str = "sysadmin", lifetime: int = 600) -> None:
        self.backend = backend
        self.name = f"lf-{backend.run_id.lower()}-lab"
        self.profile = profile
        self.lifetime = lifetime
        self.started = False
        self.image_id: str | None = None

    def start(self) -> None:
        if self.started:
            return
        self.backend._require_verified()
        spec = ContainerSpec(
            image=LAB_IMAGE,
            command=("sleep", str(self.lifetime)),
            profile=self.profile,
            detach=True,
            init=True,
            memory="128m",
            pids_limit=128,
            cpus=1.0,
            read_only_rootfs=False,  # account and ACL experiments write /etc and /lab in the container
            timeout=60,
        )
        res = self.backend.executor.run(
            ["docker", "--context", CONTEXT, *self.backend.build_run_argv(spec, self.name)],
            timeout=60,
            extra_env=docker_env(),
        )
        self.started = True  # even on failure: close() must look for a half-created container
        if not res.ok:
            msg = (res.text("stderr").strip().splitlines() or ["?"])[-1][:200]
            raise OperationError(f"lab container did not start: {msg}")
        insp = self.backend._docker("inspect", "--format", "{{.Image}}", self.name, timeout=15)
        self.image_id = insp.text().strip()

    def exec(
        self, argv: list[str], *, user: str | None = None, stdin: bytes | None = None, timeout: float = 30.0
    ) -> ExecResult:
        self.start()
        if not argv or len(argv) > 32:
            raise SafetyViolation("exec argv must have 1..32 entries")
        opts = ["exec", "--interactive"] if stdin is not None else ["exec"]
        if user is not None:
            if not USER_RE.match(user):
                raise SafetyViolation(f"invalid container user name {user!r}")
            opts += ["--user", user]
        return self.backend.executor.run(
            ["docker", "--context", CONTEXT, *opts, self.name, *argv],
            timeout=timeout,
            extra_env=docker_env(),
            stdin_data=stdin,
        )

    def close(self) -> dict[str, Any]:
        """Remove the session container; returns a cleanup record (verified only if nothing remains)."""
        if not self.started:
            return {"created": False, "verified": True, "remaining": []}
        self.backend._docker("rm", "--force", self.name, timeout=60, check=False)
        remaining = [c["name"] for c in self.backend.list_owned(self.backend.run_id)]
        return {
            "created": True,
            "container": self.name,
            "image": self.image_id,
            "remaining": remaining,
            "verified": not remaining,
        }
