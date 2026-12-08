"""Per-run context handed to operation handlers. Built by the runner, never from YAML."""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from linuxforge.core.errors import OperationTimeout
from linuxforge.core.executor import BoundedExecutor, ExecResult
from linuxforge.core.workspace import Workspace

if TYPE_CHECKING:
    from linuxforge.backends.docker import LabSession


@dataclass
class OwnedProcess:
    """A process this run started. ``start_ticks`` (field 22 of /proc/<pid>/stat) pins its identity:
    the PID cannot be reused while the unreaped child exists, and the start time is re-checked
    before any signal as a second guard."""

    name: str
    popen: subprocess.Popen[bytes]
    start_ticks: int
    port: int | None = None  # loopback port of an owned listener (FLT-02), else None


@dataclass
class OpContext:
    run_id: str
    executor: BoundedExecutor
    state_dir: Path
    step_deadline: float  # time.monotonic() value
    fs_root: Path = Path("/")  # tests point this at a fixture tree; YAML can never set it
    workspace: Workspace | None = None
    exec_log: list[ExecResult] = field(default_factory=list)
    processes: dict[str, OwnedProcess] = field(default_factory=dict)
    # processes this run killed *and reaped* (a fault): their PIDs may be reused by now, so they are
    # never signalled again; only the name and port are kept so a replacement can take over
    retired: dict[str, OwnedProcess] = field(default_factory=dict)
    lab_session: LabSession | None = None

    def remaining(self) -> float:
        left = self.step_deadline - time.monotonic()
        if left <= 0:
            raise OperationTimeout("operation deadline exceeded")
        return left

    def host_path(self, absolute: str) -> Path:
        """Map a fixed, code-defined absolute path into ``fs_root`` (never user input)."""
        if not absolute.startswith("/"):
            raise ValueError("host_path expects an absolute path defined in code")
        return self.fs_root / absolute.lstrip("/")

    def ensure_workspace(self) -> Workspace:
        if self.workspace is None:
            self.workspace = Workspace.create(self.state_dir, self.run_id)
        return self.workspace

    def run(self, argv: list[str], timeout: float | None = None) -> ExecResult:
        budget = self.remaining() if timeout is None else min(timeout, self.remaining())
        result = self.executor.run(argv, timeout=budget)
        self.exec_log.append(result)
        if result.timed_out:
            raise OperationTimeout(f"{argv[0]} exceeded its deadline")
        return result

    def lab(self) -> LabSession:
        """The run's lab container (started on first use, removed during cleanup)."""
        if self.lab_session is None:
            from linuxforge.backends.docker import DockerBackend, LabSession

            self.lab_session = LabSession(DockerBackend(self.run_id, self.executor))
        self.lab_session.start()
        return self.lab_session

    def stop_processes(self) -> list[str]:
        """Terminate and reap every process this run started; returns problems (empty = clean)."""
        problems = []
        for name, proc in list(self.processes.items()):
            try:
                self.executor.stop_owned(proc.popen)
            except (OSError, subprocess.SubprocessError) as exc:
                problems.append(f"process {name}: {exc}")
                continue
            del self.processes[name]
        return problems

    def close_lab(self) -> dict[str, Any]:
        if self.lab_session is None:
            return {"created": False, "verified": True, "remaining": []}
        return self.lab_session.close()
