"""Per-run context handed to operation handlers. Built by the runner, never from YAML."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from linuxforge.core.errors import OperationTimeout
from linuxforge.core.executor import BoundedExecutor, ExecResult
from linuxforge.core.workspace import Workspace


@dataclass
class OpContext:
    run_id: str
    executor: BoundedExecutor
    state_dir: Path
    step_deadline: float  # time.monotonic() value
    fs_root: Path = Path("/")  # tests point this at a fixture tree; YAML can never set it
    workspace: Workspace | None = None
    exec_log: list[ExecResult] = field(default_factory=list)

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
