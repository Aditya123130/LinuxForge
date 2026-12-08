"""Recovery engine for fault scenarios (REC-001...012, FLT-*, MDP p.8).

Phases, each timed on the monotonic clock and recorded in ``recovery.json``:

1. **baseline** (REC-001): run the functional probe once and keep its outputs as ``baseline``.
2. **health** (REC-002): the ``healthy`` checks must pass on the baseline. If they do not, nothing is
   injected and the run is ERROR (the target was not healthy, so no recovery can be measured).
3. **inject + confirm** (REC-003): the fault operation changes state and verifies its own effect;
   ``confirmed`` must be true (otherwise FAIL: the scenario did not happen).
4. **detect** (REC-004/005): poll the probe until it reports unhealthy, bounded by
   ``detect_timeout_seconds``. Not detected -> FAIL.
5. **recover** (REC-006/007/008): invoke the recovery operation, then poll the probe until healthy,
   bounded by ``restore_timeout_seconds`` per attempt and ``max_attempts`` attempts. Not restored ->
   FAIL. A recovery call that "succeeds" without the probe becoming healthy is not recovery.
6. **verify** (REC-009/010): functional health was just observed; ``verify`` steps and the experiment's
   assertions then compare restored outputs with the baseline (integrity).

Cleanup (REC-011/012) is run by the lifecycle afterwards, always, and its timing is added there.

Only ``OperationError``, ``SafetyViolation``, ``OperationTimeout`` and ``OSError`` from a probe count
as "unhealthy"; any other exception is a defect and propagates (the run becomes ERROR, never PASS).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from linuxforge.core.assertions import evaluate
from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError, OperationTimeout, SafetyViolation
from linuxforge.core.executor import ExecResult
from linuxforge.core.schema import ResolvedAction, ResolvedRecovery, ResolvedStep
from linuxforge.core.status import Status

EXPECTED_ERRORS = (OperationError, SafetyViolation, OperationTimeout, OSError)


@dataclass
class CallRecord:
    id: str
    op: str
    outcome: str = "not_run"  # ok | error | timeout
    duration_ms: float = 0.0
    outputs: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    execs: list[ExecResult] = field(default_factory=list)


@dataclass
class RecoveryOutcome:
    status: Status
    reason: str
    outputs: dict[str, dict[str, Any]]
    calls: list[CallRecord]


def _call(
    ctx: OpContext, cid: str, spec_name: str, run: Any, timeout: float, deadline: float, calls: list[CallRecord]
) -> CallRecord:
    """Run one handler with a bounded deadline; expected failures are recorded, not raised."""
    rec = CallRecord(cid, spec_name)
    calls.append(rec)
    ctx.step_deadline = min(time.monotonic() + timeout, deadline)
    mark = len(ctx.exec_log)
    t = time.monotonic()
    try:
        rec.outputs = run()
        if time.monotonic() > ctx.step_deadline:
            raise OperationTimeout(f"{spec_name} finished after its {timeout}s deadline")
        rec.outcome = "ok"
    except OperationTimeout as exc:
        rec.outcome, rec.error = "timeout", str(exc)
    except EXPECTED_ERRORS as exc:
        rec.outcome, rec.error = "error", f"{type(exc).__name__}: {exc}"
    finally:
        rec.duration_ms = (time.monotonic() - t) * 1000
        rec.execs = ctx.exec_log[mark:]
    return rec


def _action(ctx: OpContext, a: ResolvedAction) -> Any:
    return lambda: a.spec.check_output(a.spec.handler(ctx, a.params))


def _step(ctx: OpContext, r: ResolvedStep) -> Any:
    return lambda: r.spec.check_output(r.spec.handler(ctx, r.params))


def health(rr: ResolvedRecovery, probe: CallRecord, baseline: dict[str, Any] | None) -> tuple[bool, list[str]]:
    """(healthy, failed check ids). A probe that did not complete is unhealthy."""
    if probe.outcome != "ok":
        return False, [f"probe {probe.outcome}: {probe.error}"]
    outputs = {"probe": probe.outputs, "baseline": baseline if baseline is not None else probe.outputs}
    failed = [r.id for r in (evaluate(a, outputs) for a in rr.spec.probe.healthy) if r.outcome != "pass"]
    return not failed, failed


def run_recovery(
    rr: ResolvedRecovery, ctx: OpContext, deadline: float, record: dict[str, Any], calls: list[CallRecord]
) -> RecoveryOutcome:
    """Execute phases 1-6. ``record`` (the future recovery.json) and ``calls`` are filled in place as
    phases complete, so an interrupted run still leaves an accurate partial record."""
    spec = rr.spec
    outputs: dict[str, dict[str, Any]] = {}
    t0 = time.monotonic()
    record.update(
        {
            "applicable": True,
            "limits": {
                "max_attempts": spec.max_attempts,
                "poll_interval_seconds": spec.poll_interval_seconds,
                "detect_timeout_seconds": spec.detect_timeout_seconds,
                "restore_timeout_seconds": spec.restore_timeout_seconds,
            },
            "probe": {"op": rr.probe.spec.name, "healthy_checks": [a.id for a in spec.probe.healthy]},
            "phases": [],
            "timings_seconds": {},
        }
    )
    phases: list[dict[str, Any]] = record["phases"]
    timings: dict[str, float] = record["timings_seconds"]

    def phase(name: str, start: float, outcome: str, **extra: Any) -> None:
        phases.append(
            {"phase": name, "start_offset_s": round(start - t0, 4), "duration_s": round(time.monotonic() - start, 4),
             "outcome": outcome, **extra}
        )  # fmt: skip

    def finish(status: Status, reason: str) -> RecoveryOutcome:
        record["status"], record["reason"] = status.value, reason
        outputs["recovery"] = {
            "detected": bool(record.get("detected")),
            "recovered": bool(record.get("recovered")),
            "attempts": int(record.get("attempts_used", 0)),
            "confirmation_seconds": float(timings.get("confirmation", -1.0)),
            "detection_seconds": float(timings.get("detection", -1.0)),
            "restoration_seconds": float(timings.get("restoration", -1.0)),
        }
        return RecoveryOutcome(status, reason, outputs, calls)

    def probe(cid: str) -> CallRecord:
        return _call(ctx, cid, rr.probe.spec.name, _action(ctx, rr.probe), rr.probe.timeout, deadline, calls)

    def out_of_time() -> bool:
        return time.monotonic() >= deadline

    # 1-2. baseline and health ------------------------------------------------------------
    start = time.monotonic()
    base = probe("recovery.baseline")
    healthy, failed = health(rr, base, None)
    record["baseline"] = {"healthy": healthy, "failed_checks": failed, "outputs": base.outputs}
    phase("baseline", start, "healthy" if healthy else "unhealthy")
    if not healthy:
        return finish(Status.ERROR, f"target not healthy before the fault ({'; '.join(failed)}); nothing injected")
    outputs["baseline"] = base.outputs

    # 3. inject and confirm ----------------------------------------------------------------
    start = time.monotonic()
    inj = _call(ctx, "recovery.fault", rr.fault.spec.name, _action(ctx, rr.fault), rr.fault.timeout, deadline, calls)
    timings["confirmation"] = round(time.monotonic() - start, 4)
    confirmed = inj.outcome == "ok" and inj.outputs.get("confirmed") is True
    record["fault"] = {"op": rr.fault.spec.name, "outcome": inj.outcome, "error": inj.error, "confirmed": confirmed,
                       "outputs": inj.outputs}  # fmt: skip
    phase("inject_confirm", start, "confirmed" if confirmed else inj.outcome)
    if inj.outcome != "ok":
        return finish(Status.ERROR, f"fault injection failed: {inj.error}")
    outputs["fault"] = inj.outputs
    if not confirmed:
        return finish(Status.FAIL, "the fault operation could not confirm its own effect")

    # 4. detect ------------------------------------------------------------------------------
    start = time.monotonic()
    limit = start + spec.detect_timeout_seconds
    probes, detected_by = 0, ""
    last: CallRecord | None = None
    while time.monotonic() < limit and not out_of_time():
        probes += 1
        last = probe("recovery.detect")
        ok, failed = health(rr, last, base.outputs)
        if not ok:
            detected_by = "probe_error" if last.outcome != "ok" else "health_checks:" + ",".join(failed)
            break
        time.sleep(spec.poll_interval_seconds)
    detected = bool(detected_by)
    record.update({"detected": detected, "detection": {"probes": probes, "detected_by": detected_by}})
    if detected:
        timings["detection"] = round(time.monotonic() - start, 4)
        outputs["detected"] = last.outputs if last is not None and last.outcome == "ok" else {}
    phase("detect", start, "detected" if detected else "not_detected", probes=probes)
    if not detected:
        if out_of_time():
            return finish(Status.TIMEOUT, "experiment deadline reached while waiting for detection")
        return finish(Status.FAIL, f"fault not detected within {spec.detect_timeout_seconds}s ({probes} probes)")

    # 5. recover (bounded attempts) ---------------------------------------------------------------
    first = time.monotonic()
    attempts: list[dict[str, Any]] = []
    record["attempts"] = attempts
    restored: CallRecord | None = None
    for n in range(1, spec.max_attempts + 1):
        if out_of_time():
            break
        start = time.monotonic()
        call = _call(ctx, f"recovery.recover.{n}", rr.recover.spec.name, _action(ctx, rr.recover), rr.recover.timeout,
                     deadline, calls)  # fmt: skip
        attempt: dict[str, Any] = {"attempt": n, "op": rr.recover.spec.name, "outcome": call.outcome,
                                   "error": call.error, "call_seconds": round(call.duration_ms / 1000, 4)}  # fmt: skip
        attempts.append(attempt)
        record["attempts_used"] = n
        limit = time.monotonic() + spec.restore_timeout_seconds
        probes = 0
        while time.monotonic() < limit and not out_of_time():
            probes += 1
            pr = probe(f"recovery.restore.{n}")
            ok, failed = health(rr, pr, base.outputs)
            if ok:
                restored = pr
                break
            time.sleep(spec.poll_interval_seconds)
        attempt.update({"probes": probes, "healthy": restored is not None,
                        "attempt_seconds": round(time.monotonic() - start, 4)})  # fmt: skip
        phase(f"recover_attempt_{n}", start, "restored" if restored else "not_restored", probes=probes)
        if restored is not None:
            break
    record["recovered"] = restored is not None
    if restored is None:
        if out_of_time():
            return finish(Status.TIMEOUT, "experiment deadline reached during recovery")
        return finish(Status.FAIL, f"recovery failed: target not healthy after {len(attempts)} attempt(s)")
    timings["restoration"] = round(time.monotonic() - first, 4)
    outputs["restored"] = restored.outputs

    # 6. verify (functional health observed above; integrity via verify steps + assertions) ------
    start = time.monotonic()
    for v in rr.verify:
        vc = _call(ctx, v.step.id, v.spec.name, _step(ctx, v), v.timeout, deadline, calls)
        if vc.outcome != "ok":
            phase("verify", start, "error")
            return finish(Status.ERROR, f"verify step {v.step.id!r} failed: {vc.error}")
        outputs[v.step.id] = vc.outputs
    phase("verify", start, "ok", steps=len(rr.verify))
    return finish(Status.PASS, "fault confirmed, detected and recovered; functional health restored")


__all__ = ["CallRecord", "RecoveryOutcome", "health", "run_recovery"]
