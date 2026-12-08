"""Recovery engine (REC-001...012, TST-04/09/10): every outcome of a fault scenario, on synthetic targets.

The operations below act on an in-memory "service" owned by the test; nothing on the host changes.
They let each phase succeed or fail on demand, so the status rules can be checked exactly:
PASS only when the fault is confirmed, detected and recovered (functional health) and cleanup is
verified; a failed recovery, an undetected fault or a failed cleanup is FAIL; an unhealthy baseline
is ERROR with nothing injected; an interrupt is ERROR and cleanup still restores the target.
"""

from __future__ import annotations

import json
import os
import signal
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, Field

from linuxforge.core.context import OpContext
from linuxforge.core.errors import DefinitionError, OperationError
from linuxforge.core.lifecycle import Runner
from linuxforge.core.registry import NoParams, OperationRegistry
from linuxforge.core.status import Status
from linuxforge.evidence.verify import verify_bundle

pytestmark = [pytest.mark.integration, pytest.mark.recovery]
MakeRunner = Callable[..., Runner]


class _P(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class FaultP(_P):
    confirm: bool = True
    mode: str = "down"  # down | silent (no visible effect) | crash (probe raises)


class RecoverP(_P):
    works: bool = True
    succeed_on_attempt: int = Field(default=1, ge=1, le=5)


class CleanupP(_P):
    fail: bool = False


class Target:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.up, self.crash, self.value, self.recover_calls, self.restored_by_cleanup = True, False, "v1", 0, False
        self.injected = False


def fault_registry(t: Target, *, signal_on_probe: int | None = None) -> OperationRegistry:
    reg = OperationRegistry()
    common: dict[str, Any] = {"backends": {"native"}, "side_effect": "workspace"}
    probes = {"n": 0}

    @reg.operation("t_setup", description="make the target healthy", outputs={"ok": bool}, **common)
    def t_setup(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        t.reset()
        return {"ok": True}

    @reg.operation("t_break_baseline", description="target starts unhealthy", outputs={"ok": bool}, **common)
    def t_break_baseline(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        t.up = False
        return {"ok": True}

    @reg.operation("t_probe", description="functional probe", outputs={"up": bool, "value": str}, probe=True, **common)
    def t_probe(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        probes["n"] += 1
        if signal_on_probe is not None and probes["n"] == signal_on_probe:
            os.kill(os.getpid(), signal.SIGINT)
        if t.crash:
            raise OperationError("connection refused")
        return {"up": t.up, "value": t.value}

    @reg.operation("t_fault", description="inject", params=FaultP, outputs={"confirmed": bool}, **common)
    def t_fault(ctx: OpContext, p: FaultP) -> dict[str, Any]:
        t.injected = True
        if p.mode == "down":
            t.up = False
        elif p.mode == "crash":
            t.crash = True
        return {"confirmed": p.confirm}

    @reg.operation("t_recover", description="recover", params=RecoverP, outputs={"calls": int}, **common)
    def t_recover(ctx: OpContext, p: RecoverP) -> dict[str, Any]:
        t.recover_calls += 1
        if p.works and t.recover_calls >= p.succeed_on_attempt:
            t.up, t.crash = True, False
        return {"calls": t.recover_calls}

    @reg.operation("t_restore", description="cleanup: restore config", params=CleanupP, outputs={"ok": bool}, **common)
    def t_restore(ctx: OpContext, p: CleanupP) -> dict[str, Any]:
        if p.fail:
            raise OperationError("could not restore")
        t.up, t.crash, t.restored_by_cleanup = True, False, True
        return {"ok": True}

    @reg.operation("t_value", description="verify step", outputs={"value": str}, probe=True, **common)
    def t_value(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        return {"value": t.value}

    @reg.operation("t_readonly_bad_fault", description="no confirmed output", outputs={"x": bool}, **common)
    def t_readonly_bad_fault(ctx: OpContext, p: NoParams) -> dict[str, Any]:
        return {"x": True}

    return reg


def write_flt(
    root: Path,
    *,
    setup: str = "  - id: s\n    op: t_setup",
    fault: str = "{op: t_fault}",
    recover: str = "{op: t_recover}",
    cleanup_fail: bool = False,
    extra: str = "",
    probe_op: str = "t_probe",
    assertions: str = "",
) -> None:
    d = root / "faults"
    d.mkdir(parents=True, exist_ok=True)
    (d / "FLT-07.yaml").write_text(
        f"""\
schema_version: 1
id: FLT-07
name: Synthetic fault scenario
description: A synthetic fault scenario used by the test suite.
backend: native
timeout_seconds: 30
syllabus: [U2-09]
requirements: [FLT-07, REC-001]
operations:
{setup}
recovery:
  probe:
    op: {probe_op}
    healthy:
      - {{id: up, ref: probe.up, check: equals, expected: true}}
      - {{id: same_value, ref: probe.value, check: equals, expected_ref: baseline.value}}
  fault: {fault}
  recover: {recover}
  verify:
    - id: after
      op: t_value
  max_attempts: 3
  poll_interval_seconds: 0.1
  detect_timeout_seconds: 1
  restore_timeout_seconds: 1
{extra}
assertions:
  - {{id: value_kept, ref: after.value, check: equals, expected_ref: baseline.value}}
  - {{id: recovered, ref: recovery.recovered, check: equals, expected: true}}
{assertions}
cleanup:
  - id: restore
    op: t_restore
    args: {{fail: {str(cleanup_fail).lower()}}}
"""
    )


@pytest.fixture
def target() -> Target:
    return Target()


def _recovery_json(rec: Any) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((Path(rec.evidence_path) / "recovery.json").read_text())
    return data


def test_full_recovery_passes_with_separate_timings(
    make_runner: MakeRunner, catalogue_dir: Path, target: Target
) -> None:
    write_flt(catalogue_dir)
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.PASS, rec.reason
    r = _recovery_json(rec)
    assert r["applicable"] and r["detected"] and r["recovered"] and r["fault"]["confirmed"]
    timings = r["timings_seconds"]
    assert set(timings) == {"confirmation", "detection", "restoration", "cleanup"}
    assert all(v >= 0 for v in timings.values())
    assert [p["phase"] for p in r["phases"]] == ["baseline", "inject_confirm", "detect", "recover_attempt_1", "verify"]
    assert r["attempts_used"] == 1 and r["cleanup"]["verified"] is True
    metrics = (Path(rec.evidence_path) / "metrics.csv").read_text()
    for name in ("confirmation", "detection", "restoration", "cleanup"):
        assert f"recovery.{name}," in metrics
    assert verify_bundle(Path(rec.evidence_path)).ok
    assert target.restored_by_cleanup  # REC-011: cleanup restored the original configuration


def test_recovery_failure_is_fail_and_cleanup_still_restores(
    make_runner: MakeRunner, catalogue_dir: Path, target: Target
) -> None:
    write_flt(catalogue_dir, recover="{op: t_recover, args: {works: false}}")
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.FAIL and "recovery failed" in rec.reason
    r = _recovery_json(rec)
    assert r["recovered"] is False and r["attempts_used"] == 3 and len(r["attempts"]) == 3
    assert "restoration" not in r["timings_seconds"]
    assert target.recover_calls == 3  # REC-008: bounded retries
    assert target.restored_by_cleanup and rec.cleanup["verified"]


def test_recovery_succeeding_on_a_retry_passes(make_runner: MakeRunner, catalogue_dir: Path, target: Target) -> None:
    write_flt(catalogue_dir, recover="{op: t_recover, args: {succeed_on_attempt: 2}}")
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.PASS, rec.reason
    r = _recovery_json(rec)
    assert r["attempts_used"] == 2 and [a["healthy"] for a in r["attempts"]] == [False, True]


def test_undetected_fault_is_fail(make_runner: MakeRunner, catalogue_dir: Path, target: Target) -> None:
    write_flt(catalogue_dir, fault="{op: t_fault, args: {mode: silent}}")
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.FAIL and "not detected" in rec.reason
    r = _recovery_json(rec)
    assert r["detected"] is False and r["detection"]["probes"] >= 2 and "attempts" not in r


def test_probe_error_counts_as_detection_and_must_recover(
    make_runner: MakeRunner, catalogue_dir: Path, target: Target
) -> None:
    write_flt(catalogue_dir, fault="{op: t_fault, args: {mode: crash}}")
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.PASS, rec.reason
    assert _recovery_json(rec)["detection"]["detected_by"] == "probe_error"


def test_unconfirmed_fault_is_fail(make_runner: MakeRunner, catalogue_dir: Path, target: Target) -> None:
    write_flt(catalogue_dir, fault="{op: t_fault, args: {confirm: false}}")
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.FAIL and "confirm" in rec.reason
    assert _recovery_json(rec)["fault"]["confirmed"] is False


def test_unhealthy_baseline_is_error_and_nothing_is_injected(
    make_runner: MakeRunner, catalogue_dir: Path, target: Target
) -> None:
    write_flt(catalogue_dir, setup="  - id: s\n    op: t_setup\n  - id: b\n    op: t_break_baseline")
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.ERROR and "not healthy before the fault" in rec.reason
    assert target.injected is False
    r = _recovery_json(rec)
    assert r["baseline"]["healthy"] is False and "fault" not in r


def test_cleanup_failure_is_fail_even_after_recovery(
    make_runner: MakeRunner, catalogue_dir: Path, target: Target
) -> None:
    write_flt(catalogue_dir, cleanup_fail=True)
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.FAIL and not rec.cleanup["verified"]
    r = _recovery_json(rec)
    assert r["recovered"] is True and r["cleanup"]["verified"] is False and r["run_status"] == "FAIL"


def test_interrupt_during_detection_is_error_and_cleanup_restores(
    make_runner: MakeRunner, catalogue_dir: Path, target: Target
) -> None:
    write_flt(catalogue_dir, fault="{op: t_fault, args: {mode: silent}}")
    before = signal.getsignal(signal.SIGINT)
    rec = make_runner(registry=fault_registry(target, signal_on_probe=3)).run("FLT-07")
    assert rec.status == Status.ERROR and rec.interrupted and "SIGINT" in rec.reason
    assert target.injected and target.restored_by_cleanup and rec.cleanup["verified"]
    r = _recovery_json(rec)  # partial record survives the interrupt
    assert r["fault"]["confirmed"] is True and "detected" not in r
    assert signal.getsignal(signal.SIGINT) is before
    assert verify_bundle(Path(rec.evidence_path)).ok


def test_failed_setup_never_injects(make_runner: MakeRunner, catalogue_dir: Path, target: Target) -> None:
    write_flt(catalogue_dir, setup="  - id: s\n    op: t_restore\n    args: {fail: true}")
    rec = make_runner(registry=fault_registry(target)).run("FLT-07")
    assert rec.status == Status.ERROR and target.injected is False
    assert _recovery_json(rec)["executed"] is False


# ---------------------------------------------------------------------------- schema rules
@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"probe_op": "t_fault"}, "must be a read-only"),
        ({"fault": "{op: t_value}"}, "must change state and report 'confirmed'"),
        ({"fault": "{op: t_readonly_bad_fault}"}, "must change state and report 'confirmed'"),
        ({"recover": "{op: t_value}"}, "recovery 't_value' must be a state-changing"),
        ({"setup": "  - id: baseline\n    op: t_setup"}, "reserved"),
        ({"assertions": "  - {id: x, ref: nosuch.value, check: present}"}, "unknown operation step"),
    ],
)
def test_invalid_fault_definitions_are_rejected(
    make_runner: MakeRunner, catalogue_dir: Path, target: Target, kwargs: dict[str, str], match: str
) -> None:
    write_flt(catalogue_dir, **kwargs)
    with pytest.raises(DefinitionError, match=match):
        make_runner(registry=fault_registry(target)).run("FLT-07")


def test_recovery_block_only_on_flt_ids(make_runner: MakeRunner, catalogue_dir: Path, target: Target) -> None:
    write_flt(catalogue_dir)
    src = (catalogue_dir / "faults" / "FLT-07.yaml").read_text()
    (catalogue_dir / "faults" / "FLT-07.yaml").unlink()
    (catalogue_dir / "faults" / "EXP-007.yaml").write_text(src.replace("id: FLT-07", "id: EXP-007"))
    with pytest.raises(DefinitionError, match="only they may have one"):
        make_runner(registry=fault_registry(target)).run("EXP-007")
