"""Execution lifecycle (ADR-06; CORE-009..CORE-014, SAFE-05, NEG-09).

CREATED -> VALIDATED -> PREFLIGHT -> EXECUTING -> ASSERTING -> CLEANUP -> FINALIZED

* Validation errors (unknown experiment, schema, unknown operation) raise before anything runs.
* PREFLIGHT refuses root and checks every declared capability; unmet -> BLOCKED, nothing executes.
* A dry run stops after PREFLIGHT with SKIP: no workspace, no subprocess, no evidence.
* EXECUTING runs registered handlers only, each with a deadline bounded by the experiment deadline.
* SIGINT/SIGTERM during EXECUTING/ASSERTING raise RunInterrupted -> status ERROR, interrupted=true;
  during CLEANUP signals are deferred so cleanup always completes.
* CLEANUP always runs (cleanup steps, owned process groups, owned workspace). Unverified cleanup
  forces at least FAIL: a run is never PASS with leftovers.
* FINALIZED writes the evidence bundle; a write failure makes the run ERROR.
"""

from __future__ import annotations

import itertools
import os
import platform
import signal
import sys
import threading
import time
import traceback
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

from linuxforge import EVIDENCE_SCHEMA_VERSION, __version__
from linuxforge.core import catalogue
from linuxforge.core.assertions import AssertionResult, evaluate
from linuxforge.core.capabilities import Check, check_capabilities
from linuxforge.core.context import OpContext
from linuxforge.core.errors import (
    EvidenceError,
    LinuxForgeError,
    OperationError,
    OperationTimeout,
    RunInterrupted,
    SafetyViolation,
)
from linuxforge.core.executor import BoundedExecutor, ExecResult
from linuxforge.core.registry import OperationRegistry
from linuxforge.core.schema import ResolvedStep
from linuxforge.core.status import Status, worst
from linuxforge.core.workspace import default_state_dir
from linuxforge.evidence.provenance import definition_sha256, source_revision
from linuxforge.evidence.report import render_run_report
from linuxforge.evidence.writer import new_run_id, to_json, utc_now, write_bundle
from linuxforge.safety.guards import Redactor, running_as_root

NOT_INJECTED = {
    "applicable": True,
    "executed": False,
    "reason": "setup operations did not complete; no fault was injected",
}


class Phase(StrEnum):
    CREATED = "CREATED"
    VALIDATED = "VALIDATED"
    PREFLIGHT = "PREFLIGHT"
    EXECUTING = "EXECUTING"
    RECOVERY = "RECOVERY"  # fault scenarios only (REC-001...010)
    ASSERTING = "ASSERTING"
    CLEANUP = "CLEANUP"
    FINALIZED = "FINALIZED"


@dataclass
class StepRecord:
    id: str
    op: str
    outcome: str = "not_run"  # ok | error | timeout | interrupted | not_run
    duration_ms: float = 0.0
    outputs: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    execs: list[ExecResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "op": self.op,
            "outcome": self.outcome,
            "duration_ms": round(self.duration_ms, 3),
            "outputs": self.outputs,
            "error": self.error,
            "subprocesses": len(self.execs),
        }


@dataclass
class RunRecord:
    run_id: str
    experiment_id: str
    experiment_name: str
    backend: str
    dry_run: bool
    status: Status = Status.ERROR
    reason: str = ""
    interrupted: bool = False
    started_at: str = ""
    finished_at: str = ""
    phases: list[dict[str, Any]] = field(default_factory=list)
    capabilities: list[Check] = field(default_factory=list)
    steps: list[StepRecord] = field(default_factory=list)
    assertions: list[AssertionResult] = field(default_factory=list)
    cleanup: dict[str, Any] = field(default_factory=dict)
    evidence_path: str | None = None
    evidence_error: str | None = None
    plan: list[dict[str, Any]] = field(default_factory=list)
    provenance: dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    recovery: dict[str, Any] = field(default_factory=dict)
    extra_outputs: dict[str, dict[str, Any]] = field(default_factory=dict)

    def summary(self) -> dict[str, Any]:
        passed = sum(a.outcome == "pass" for a in self.assertions)
        return {
            "run_id": self.run_id,
            "experiment": self.experiment_id,
            "name": self.experiment_name,
            "backend": self.backend,
            "status": self.status.value,
            "reason": self.reason,
            "interrupted": self.interrupted,
            "dry_run": self.dry_run,
            "assertions": {
                "total": len(self.assertions),
                "passed": passed,
                "failed": len(self.assertions) - passed,
            },
            "cleanup_verified": self.cleanup.get("verified"),
            "evidence": self.evidence_path,
            "evidence_error": self.evidence_error,
        } | ({"recovery": {k: self.recovery.get(k) for k in ("executed", "detected", "recovered", "reason",
                                                              "attempts_used", "timings_seconds", "status")}}
             if self.recovery else {})  # fmt: skip


CapabilityProbe = Callable[[set[str]], list[Check]]


class _SignalGuard:
    """Turns SIGINT/SIGTERM into RunInterrupted, or records them while deferred (cleanup)."""

    def __init__(self) -> None:
        self.deferred = False
        self.received: str | None = None
        self._old: dict[int, Any] = {}

    def _handler(self, signum: int, _frame: Any) -> None:
        name = signal.Signals(signum).name
        self.received = self.received or name
        if not self.deferred:
            raise RunInterrupted(name)

    @contextmanager
    def installed(self) -> Iterator[_SignalGuard]:
        active = threading.current_thread() is threading.main_thread()
        if active:
            for sig in (signal.SIGINT, signal.SIGTERM):
                self._old[sig] = signal.signal(sig, self._handler)
        try:
            yield self
        finally:
            if active:
                for signum, old in self._old.items():
                    signal.signal(signum, old)


class Runner:
    def __init__(
        self,
        registry: OperationRegistry,
        *,
        evidence_root: Path,
        state_dir: Path | None = None,
        catalogue_root: Path | None = None,
        capability_probe: CapabilityProbe | None = None,
        fs_root: Path = Path("/"),
        redactor: Redactor | None = None,
        executor_factory: Callable[[], BoundedExecutor] = BoundedExecutor,
    ) -> None:
        self.registry = registry
        self.evidence_root = evidence_root
        self.state_dir = state_dir or default_state_dir()
        self.catalogue_root = catalogue_root
        self.capability_probe = capability_probe or check_capabilities
        self.fs_root = fs_root
        self.redactor = redactor
        self.executor_factory = executor_factory

    # ------------------------------------------------------------------ public
    def run(self, exp_id: str, *, dry_run: bool = False) -> RunRecord:
        t0 = time.monotonic()
        run_id = new_run_id()
        started = utc_now()
        # VALIDATED: raises DefinitionError / UnknownExperimentError before anything is executed.
        loaded = catalogue.load(exp_id, self.registry, self.catalogue_root)
        exp = loaded.experiment
        rec = RunRecord(run_id, exp.id, exp.name, exp.backend, dry_run, started_at=started)
        rec.phases.append({"phase": Phase.CREATED, "at": started})
        rec.phases.append({"phase": Phase.VALIDATED, "at": utc_now()})
        rec.plan = [self._plan_entry(r, "operation") for r in loaded.operations]
        if loaded.recovery is not None:
            rr = loaded.recovery
            for kind, a in (("probe", rr.probe), ("fault", rr.fault), ("recover", rr.recover)):
                rec.plan.append({"kind": kind, "id": f"recovery.{kind}", "op": a.spec.name,
                                 "side_effect": a.spec.side_effect, "timeout_seconds": a.timeout,
                                 "args": a.params.model_dump(), "requires": sorted(a.spec.requires)})  # fmt: skip
            rec.plan += [self._plan_entry(r, "verify") for r in rr.verify]
        rec.plan += [self._plan_entry(r, "cleanup") for r in loaded.cleanup]
        rec.steps = [StepRecord(r.step.id, r.spec.name) for r in loaded.operations]

        guard = _SignalGuard()
        statuses: list[Status] = []
        executor = self.executor_factory()
        ctx_holder: dict[str, OpContext] = {}
        with guard.installed():
            try:
                self._phase(rec, Phase.PREFLIGHT)
                blocked = self._preflight(rec, loaded)
                if blocked:
                    statuses.append(Status.BLOCKED)
                    rec.reason = blocked
                elif dry_run:
                    statuses.append(Status.SKIP)
                    rec.reason = "dry run: definition validated and capabilities checked; nothing executed"
                else:
                    deadline = time.monotonic() + exp.timeout_seconds
                    self._phase(rec, Phase.EXECUTING)
                    statuses.append(self._execute(rec, loaded.operations, executor, deadline, ctx_holder))
                    if loaded.recovery is not None:
                        if statuses[-1] == Status.PASS:
                            self._phase(rec, Phase.RECOVERY)
                            statuses.append(self._recover(rec, loaded, ctx_holder["ctx"], deadline))
                        else:
                            rec.recovery = dict(NOT_INJECTED)
                    self._phase(rec, Phase.ASSERTING)
                    outputs = {s.id: s.outputs for s in rec.steps if s.outcome == "ok"} | rec.extra_outputs
                    rec.assertions = [evaluate(a, outputs) for a in exp.assertions]
                    failed = [a for a in rec.assertions if a.outcome == "fail" and a.mandatory]
                    if failed:
                        statuses.append(Status.FAIL)
                        rec.reason = rec.reason or f"{len(failed)} mandatory assertion(s) failed: " + ", ".join(
                            a.id for a in failed
                        )
                    else:
                        statuses.append(Status.PASS)
            except RunInterrupted as exc:
                rec.interrupted = True
                statuses.append(Status.ERROR)
                rec.reason = f"interrupted by {exc.signal_name} during {rec.phases[-1]['phase']}"
                for s in rec.steps:
                    if s.outcome == "not_run" and s.error is None:
                        s.error = "not run: interrupted"
            except Exception as exc:  # an internal failure is ERROR, never a silent pass
                statuses.append(Status.ERROR)
                rec.reason = f"internal error during {rec.phases[-1]['phase']}: {type(exc).__name__}: {exc}"
            finally:
                guard.deferred = True  # cleanup must complete even if the operator presses Ctrl-C again
                if not dry_run and Status.BLOCKED not in statuses:
                    self._phase(rec, Phase.CLEANUP)
                    rec.cleanup = self._cleanup(loaded.cleanup, executor, ctx_holder)
                    if not rec.cleanup["verified"]:
                        statuses.append(Status.FAIL)
                        rec.reason = rec.reason or "cleanup could not be verified: " + "; ".join(
                            rec.cleanup["problems"]
                        )
                else:
                    rec.cleanup = {
                        "applicable": False,
                        "verified": True,
                        "problems": [],
                        "note": "nothing was executed, so nothing needed cleanup",
                    }
                if guard.received and not rec.interrupted:
                    rec.interrupted = True
                    statuses.append(Status.ERROR)
                    rec.reason = rec.reason or f"interrupted by {guard.received} during cleanup"

        rec.status = worst(*statuses) if statuses else Status.ERROR
        if rec.status == Status.PASS:
            rec.reason = "all mandatory assertions passed and cleanup was verified"
        rec.finished_at = utc_now()
        rec.duration_ms = (time.monotonic() - t0) * 1000
        self._phase(rec, Phase.FINALIZED)
        if not dry_run:
            try:
                rec.provenance = provenance = {
                    "definition_sha256": definition_sha256(loaded.raw),
                    "definition_path": f"{loaded.path.parent.name}/{loaded.path.name}",
                    **source_revision(self.executor_factory()),
                }
                files = self._evidence_files(rec, loaded, t0, provenance)
                files["report.html"] = render_run_report(files, __version__)  # EVD-011/015: view of the records
                path = write_bundle(
                    self.evidence_root,
                    run_id,
                    files,
                    {"experiment_id": exp.id, "status": rec.status.value, "provenance": provenance},
                )
                rec.evidence_path = str(path)
            except (OSError, LinuxForgeError) as exc:
                rec.evidence_error = f"{type(exc).__name__}: {exc}"
                rec.status = Status.ERROR
                rec.reason = f"evidence could not be written: {exc}"
        return rec

    # ------------------------------------------------------------------ phases
    @staticmethod
    def _phase(rec: RunRecord, phase: Phase) -> None:
        rec.phases.append({"phase": phase, "at": utc_now(), "t": time.monotonic()})

    @staticmethod
    def _plan_entry(r: ResolvedStep, kind: str) -> dict[str, Any]:
        return {
            "kind": kind,
            "id": r.step.id,
            "op": r.spec.name,
            "side_effect": r.spec.side_effect,
            "timeout_seconds": r.timeout,
            "args": r.params.model_dump(),
            "requires": sorted(r.spec.requires),
        }

    def _preflight(self, rec: RunRecord, loaded: catalogue.LoadedExperiment) -> str | None:
        if running_as_root():
            return "refusing to run as root (SAFE-01)"
        names = set(loaded.experiment.requires)
        for r in loaded.operations + loaded.cleanup:
            names |= set(r.spec.requires)
        if loaded.experiment.backend == "native":
            names |= {"linux", "non_root"}
        rec.capabilities = self.capability_probe(names)
        missing = [c for c in rec.capabilities if c.state != "available"]
        if missing:
            return "missing capabilities: " + "; ".join(f"{c.name} ({c.state}: {c.detail})" for c in missing)
        return None

    def _execute(
        self,
        rec: RunRecord,
        ops: list[ResolvedStep],
        executor: BoundedExecutor,
        deadline: float,
        ctx_holder: dict[str, OpContext],
    ) -> Status:
        ctx = OpContext(
            run_id=rec.run_id,
            executor=executor,
            state_dir=self.state_dir,
            step_deadline=deadline,
            fs_root=self.fs_root,
        )
        ctx_holder["ctx"] = ctx
        result = Status.PASS
        for r, srec in zip(ops, rec.steps, strict=True):
            now = time.monotonic()
            if now >= deadline:
                srec.outcome, srec.error = "timeout", "experiment deadline reached before this step"
                rec.reason = rec.reason or f"experiment timeout ({rec.experiment_id}) before step {r.step.id!r}"
                return Status.TIMEOUT
            ctx.step_deadline = min(now + r.timeout, deadline)
            mark = len(ctx.exec_log)
            start = time.monotonic()
            try:
                out = r.spec.handler(ctx, r.params)
                if time.monotonic() > ctx.step_deadline:
                    raise OperationTimeout(f"operation finished after its {r.timeout}s deadline")
                srec.outputs = r.spec.check_output(out)
                srec.outcome = "ok"
            except OperationTimeout as exc:
                srec.outcome, srec.error = "timeout", str(exc)
                rec.reason = rec.reason or f"step {r.step.id!r} timed out: {exc}"
                result = Status.TIMEOUT
            except (OperationError, SafetyViolation, OSError) as exc:
                srec.outcome, srec.error = "error", f"{type(exc).__name__}: {exc}"
                rec.reason = rec.reason or f"step {r.step.id!r} failed: {exc}"
                result = Status.ERROR
            except RunInterrupted:
                srec.outcome, srec.error = "interrupted", "interrupted by signal"
                raise
            except Exception as exc:  # a handler bug must never look like success
                tb = traceback.extract_tb(exc.__traceback__)[-1]
                srec.outcome = "error"
                srec.error = f"unexpected {type(exc).__name__} at {Path(tb.filename).name}:{tb.lineno}: {exc}"
                rec.reason = rec.reason or f"step {r.step.id!r} raised an unexpected error"
                result = Status.ERROR
            finally:
                srec.duration_ms = (time.monotonic() - start) * 1000
                srec.execs = ctx.exec_log[mark:]
            if result != Status.PASS:
                for rest in rec.steps:
                    if rest.outcome == "not_run" and rest.error is None:
                        rest.error = "not run: an earlier step did not complete"
                return result
        return result

    def _recover(self, rec: RunRecord, loaded: catalogue.LoadedExperiment, ctx: OpContext, deadline: float) -> Status:
        from linuxforge.core.recovery import CallRecord, run_recovery

        if loaded.recovery is None:  # pragma: no cover - guarded by the caller
            raise RuntimeError("no recovery block")
        rec.recovery = {"executed": True}
        calls: list[CallRecord] = []
        try:
            outcome = run_recovery(loaded.recovery, ctx, deadline, rec.recovery, calls)
        finally:  # even when interrupted: completed engine calls stay in the step trail and evidence
            rec.steps.extend(
                StepRecord(c.id, c.op, c.outcome, c.duration_ms, c.outputs, c.error, c.execs) for c in calls
            )
        rec.extra_outputs = outcome.outputs
        if outcome.status != Status.PASS:
            rec.reason = rec.reason or outcome.reason
        return outcome.status

    def _cleanup(
        self, steps: list[ResolvedStep], executor: BoundedExecutor, ctx_holder: dict[str, OpContext]
    ) -> dict[str, Any]:
        problems: list[str] = []
        done: list[dict[str, Any]] = []
        ctx = ctx_holder.get("ctx")
        for r in steps:
            if ctx is None:
                break
            ctx.step_deadline = time.monotonic() + r.timeout
            try:
                r.spec.handler(ctx, r.params)
                done.append({"id": r.step.id, "op": r.spec.name, "outcome": "ok"})
            except Exception as exc:  # cleanup failures are recorded, never raised past here
                problems.append(f"cleanup step {r.step.id!r}: {type(exc).__name__}: {exc}")
                done.append({"id": r.step.id, "op": r.spec.name, "outcome": "error", "error": str(exc)})
        if ctx is not None:
            problems.extend(ctx.stop_processes())
        remaining = executor.ledger.terminate_all()
        if remaining:
            problems.append(f"process groups still alive: {remaining}")
        docker_info: dict[str, Any] | str = "no run container created"
        if ctx is not None and ctx.lab_session is not None:
            try:
                docker_info = ctx.close_lab()
            except Exception as exc:  # cleanup must record, never raise
                docker_info = {"created": True, "verified": False, "error": f"{type(exc).__name__}: {exc}"}
            if not docker_info.get("verified"):
                problems.append(f"lab container not verified removed: {docker_info}")
        ws_info: dict[str, Any] = {"created": False}
        if ctx is not None and ctx.workspace is not None:
            leftovers = ctx.workspace.teardown()
            ws_info = {"created": True, "removed": not leftovers, "leftovers": leftovers}
            problems.extend(f"workspace: {x}" for x in leftovers)
        return {
            "applicable": True,
            "steps": done,
            "process_groups_remaining": remaining,
            "workspace": ws_info,
            "docker_resources": docker_info,
            "verified": not problems,
            "problems": problems,
        }

    # ------------------------------------------------------------------ evidence
    def _redactor(self) -> Redactor:
        if self.redactor is None:
            self.redactor = Redactor()
        return self.redactor

    def _evidence_files(
        self, rec: RunRecord, loaded: catalogue.LoadedExperiment, t0: float, provenance: dict[str, Any]
    ) -> dict[str, bytes]:
        red = self._redactor()

        def j(obj: Any) -> bytes:
            return red(to_json(obj).decode("utf-8")).encode("utf-8")

        exp = loaded.experiment
        phases = [{"phase": str(p["phase"]), "at": p["at"]} for p in rec.phases]
        result = {
            "evidence_schema_version": EVIDENCE_SCHEMA_VERSION,
            **rec.summary(),
            "evidence": None,
            "started_at": rec.started_at,
            "finished_at": rec.finished_at,
            "phases": phases,
            "steps": [s.to_dict() for s in rec.steps],
            "capabilities": [c.to_dict() for c in rec.capabilities],
            "syllabus": list(exp.syllabus),
            "requirements": list(exp.requirements),
            "provenance": provenance,
            "status_semantics": "PASS = all mandatory assertions passed and cleanup verified",
        }
        u = os.uname()
        osr = next((s.outputs for s in rec.steps if s.op == "read_os_release" and s.outcome == "ok"), None)
        environment = {
            "hostname": "<redacted>",
            "uid": os.getuid(),
            "kernel_release": u.release,
            "machine": u.machine,
            "os_pretty_name": (osr or {}).get("pretty_name"),
            "python": f"{platform.python_implementation()} {platform.python_version()}",
            "platform": sys.platform,
            "linuxforge_version": __version__,
            "backend": exp.backend,
            "wsl": "microsoft" in u.release.lower(),
            "capabilities": [c.to_dict() for c in rec.capabilities],
            "redaction": "hostname, user name, home path, host IPv4 addresses, link-local IPv6 and MACs are replaced",
        }
        out_lines, err_lines = [], []
        for s in rec.steps:
            for e in s.execs:
                hdr = (
                    f"### step={s.id} op={s.op} argv={e.argv} rc={e.returncode} timed_out={e.timed_out} "
                    f"truncated={e.stdout_truncated or e.stderr_truncated} duration_ms={e.duration_ns / 1e6:.3f}\n"
                )
                out_lines.append(hdr + e.text("stdout"))
                err_lines.append(hdr + e.text("stderr"))
        if not out_lines:
            out_lines.append("# no subprocess was executed in this run\n")
            err_lines.append("# no subprocess was executed in this run\n")
        metrics = ["metric,value,unit"]
        marks = [p for p in rec.phases if "t" in p]
        for a, b in itertools.pairwise(marks):
            metrics.append(f"phase.{str(a['phase']).lower()}.duration,{(b['t'] - a['t']) * 1000:.3f},ms")
        for s in rec.steps:
            metrics.append(f"step.{s.id}.duration,{s.duration_ms:.3f},ms")
        metrics.append(f"run.total.duration,{(time.monotonic() - t0) * 1000:.3f},ms")
        metrics.append(f"run.subprocesses,{sum(len(s.execs) for s in rec.steps)},count")
        recovery: dict[str, Any]
        if loaded.recovery is None:
            recovery = {
                "applicable": False,
                "reason": f"{exp.id} injects no fault, so there is no recovery to measure (recovery "
                "benchmarking applies to fault-injection experiments)",
            }
        else:  # REC-011/012: cleanup restores the original configuration; its timing is recorded here
            recovery = {"applicable": True, **rec.recovery, "requirements": "REC-001..REC-012"}
            idx = {str(p["phase"]): p for p in rec.phases if "t" in p}
            if "CLEANUP" in idx and "FINALIZED" in idx:
                cleanup_s = round(idx["FINALIZED"]["t"] - idx["CLEANUP"]["t"], 4)
                recovery.setdefault("timings_seconds", {})["cleanup"] = cleanup_s
            recovery["cleanup"] = {"verified": rec.cleanup.get("verified"), "problems": rec.cleanup.get("problems", [])}
            recovery["run_status"] = rec.status.value
            for name, value in sorted(recovery.get("timings_seconds", {}).items()):
                metrics.append(f"recovery.{name},{value * 1000:.3f},ms")
            metrics.append(f"recovery.attempts,{recovery.get('attempts_used', 0)},count")
        return {
            "environment.json": j(environment),
            "experiment.yaml": red(loaded.raw.decode("utf-8")).encode("utf-8"),
            "result.json": j(result),
            "stdout.log": red("".join(out_lines)).encode("utf-8"),
            "stderr.log": red("".join(err_lines)).encode("utf-8"),
            "assertions.json": j(
                {"assertions": [a.to_dict() for a in rec.assertions], "evaluated": bool(rec.assertions)}
            ),
            "metrics.csv": ("\n".join(metrics) + "\n").encode("utf-8"),
            "recovery.json": j(recovery),
            "cleanup.json": j(rec.cleanup),
        }


__all__ = ["EvidenceError", "Phase", "RunRecord", "Runner", "StepRecord"]
