"""Rootless Docker backend foundation (ADR-07, PCR-04; SAFE-03, SAFE-06, NEG-05).

Day 1 scope: probing and a narrow, code-only container API for the backend's own tests. No
experiment definition can reach this module yet (no docker operation is registered).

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
ALLOWED_IMAGES = frozenset({"alpine:latest", "hello-world:latest"})
_MEM_RE = re.compile(r"^[1-9]\d{0,4}m$")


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
    namespaces, volumes, devices, capabilities to add, or extra CLI options."""

    image: str
    command: tuple[str, ...]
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
        argv = [
            "run",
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
        filters = ["--filter", f"label={OWNED_LABEL}=true"]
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
        """Remove containers carrying the ownership label (optionally only one run's). No prune."""
        owned = self.list_owned(run_id)
        removed: list[str] = []
        failed: list[str] = []
        for c in owned:
            labels = c["labels"]
            if f"{OWNED_LABEL}=true" not in labels.split(","):  # double-check before deleting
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
