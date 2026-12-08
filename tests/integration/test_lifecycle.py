"""Execution lifecycle outcomes (CORE-009..014, SAFE-05, NEG-09): every branch maps to the right status."""

from __future__ import annotations

import json
import signal
from collections.abc import Callable
from pathlib import Path

import pytest
from tests.conftest import build_test_registry, write_exp

from linuxforge.core.capabilities import Check
from linuxforge.core.lifecycle import Runner
from linuxforge.core.status import Status
from linuxforge.evidence.verify import verify_bundle
from linuxforge.evidence.writer import REQUIRED_FILES

pytestmark = pytest.mark.integration
MakeRunner = Callable[..., Runner]


def result_json(rec_path: str | None) -> dict[str, object]:
    assert rec_path
    data = json.loads((Path(rec_path) / "result.json").read_text())
    assert isinstance(data, dict)
    return data


def test_pass_writes_verifiable_evidence(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(catalogue_dir)
    rec = make_runner().run("EXP-001")
    assert rec.status == Status.PASS and rec.cleanup["verified"] and not rec.interrupted
    assert [p["phase"] for p in rec.phases] == [
        "CREATED",
        "VALIDATED",
        "PREFLIGHT",
        "EXECUTING",
        "ASSERTING",
        "CLEANUP",
        "FINALIZED",
    ]
    bundle = Path(rec.evidence_path or "")
    assert {p.name for p in bundle.iterdir()} == {*REQUIRED_FILES, "report.html", "SHA256SUMS"}
    rep = verify_bundle(bundle)
    assert rep.ok and rep.status == "PASS", rep.problems
    manifest = json.loads((bundle / "manifest.json").read_text())
    assert manifest["missing"] == []  # Day 5: report.html is rendered and checksummed with the rest
    assert "report.html" in (bundle / "SHA256SUMS").read_text()
    assert not list(bundle.parent.glob(".*.partial"))


def test_assertion_failure_is_fail(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(catalogue_dir, assertions="  - id: a1\n    ref: c.number\n    check: equals\n    expected: 41")
    rec = make_runner().run("EXP-001")
    assert rec.status == Status.FAIL and "a1" in rec.reason
    assert result_json(rec.evidence_path)["status"] == "FAIL"


def test_advisory_assertion_failure_does_not_fail(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(
        catalogue_dir,
        assertions="  - id: a1\n    ref: c.number\n    check: equals\n    expected: 41\n"
        "    mandatory: false\n  - id: a2\n    ref: c.flag\n    check: equals\n"
        "    expected: true",
    )
    assert make_runner().run("EXP-001").status == Status.PASS


@pytest.mark.parametrize(
    ("op", "status", "fragment"),
    [
        ("op_error", Status.ERROR, "simulated"),
        ("broken_contract", Status.ERROR, "contract"),
        ("handler_bug", Status.ERROR, "ZeroDivisionError"),
    ],
)
def test_operation_failures_are_error(
    make_runner: MakeRunner, catalogue_dir: Path, op: str, status: Status, fragment: str
) -> None:
    write_exp(
        catalogue_dir,
        operations=f"  - id: c\n    op: {op}\n  - id: d\n    op: const_value",
        assertions="  - id: a1\n    ref: d.number\n    check: equals\n    expected: 42",
    )
    rec = make_runner().run("EXP-001")
    assert rec.status == status and fragment in (rec.steps[0].error or "")
    assert rec.steps[1].outcome == "not_run"  # fail fast: later steps do not run
    assert rec.assertions[0].outcome == "fail"  # their outputs are missing, never assumed


def test_step_timeout(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(
        catalogue_dir,
        operations="  - id: s\n    op: slow\n    args: {seconds: 3.0}\n    timeout_seconds: 0.3",
        assertions="  - id: a1\n    ref: s.slept\n    check: present",
    )
    rec = make_runner().run("EXP-001")
    assert rec.status == Status.TIMEOUT and rec.steps[0].outcome == "timeout"


def test_experiment_deadline_bounds_steps(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(
        catalogue_dir,
        timeout=0.4,
        operations="  - id: s\n    op: slow\n    args: {seconds: 0.3}\n"
        "  - id: t\n    op: slow\n    args: {seconds: 0.3}",
        assertions="  - id: a1\n    ref: t.slept\n    check: present",
    )
    rec = make_runner().run("EXP-001")
    assert rec.status == Status.TIMEOUT


def test_missing_capability_blocks_without_executing(
    make_runner: MakeRunner, catalogue_dir: Path, tmp_path: Path
) -> None:
    write_exp(
        catalogue_dir,
        operations="  - id: w\n    op: ws_note\n    args: {name: note}",
        assertions="  - id: a1\n    ref: w.name\n    check: present",
    )

    def probe(names: set[str]) -> list[Check]:
        return [Check(n, "configured", "unavailable" if n == "non_root" else "available", "test") for n in names]

    rec = make_runner(probe=probe).run("EXP-001")
    assert rec.status == Status.BLOCKED and "non_root" in rec.reason
    assert rec.steps[0].outcome == "not_run" and not (tmp_path / "state" / "work").exists()
    assert verify_bundle(Path(rec.evidence_path or "")).status == "BLOCKED"


def test_root_is_blocked(make_runner: MakeRunner, catalogue_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write_exp(catalogue_dir)
    monkeypatch.setattr("linuxforge.core.lifecycle.running_as_root", lambda: True)
    rec = make_runner().run("EXP-001")
    assert rec.status == Status.BLOCKED and "root" in rec.reason and rec.steps[0].outcome == "not_run"


def test_dry_run_executes_nothing(make_runner: MakeRunner, catalogue_dir: Path, tmp_path: Path) -> None:
    write_exp(
        catalogue_dir,
        operations="  - id: w\n    op: ws_note\n    args: {name: note}",
        assertions="  - id: a1\n    ref: w.name\n    check: present",
    )
    rec = make_runner().run("EXP-001", dry_run=True)
    assert rec.status == Status.SKIP and rec.evidence_path is None and rec.plan[0]["op"] == "ws_note"
    assert not (tmp_path / "evidence").exists() and not (tmp_path / "state" / "work").exists()


def test_workspace_is_torn_down(make_runner: MakeRunner, catalogue_dir: Path, tmp_path: Path) -> None:
    write_exp(
        catalogue_dir,
        operations="  - id: w\n    op: ws_note\n    args: {name: note}",
        assertions="  - id: a1\n    ref: w.name\n    check: equals\n    expected: note",
    )
    rec = make_runner().run("EXP-001")
    assert rec.status == Status.PASS and rec.cleanup["workspace"] == {"created": True, "removed": True, "leftovers": []}
    assert list((tmp_path / "state" / "work").iterdir()) == []


def test_cleanup_leftovers_force_fail(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(
        catalogue_dir,
        operations="  - id: w\n    op: ws_plant_foreign",
        assertions="  - id: a1\n    ref: w.name\n    check: present",
    )
    rec = make_runner().run("EXP-001")
    assert all(a.outcome == "pass" for a in rec.assertions)
    assert rec.status == Status.FAIL and not rec.cleanup["verified"] and "cleanup" in rec.reason


def test_cleanup_step_failure_is_never_pass(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(catalogue_dir, cleanup="cleanup:\n  - id: cl\n    op: ws_cleanup")
    rec = make_runner(registry=build_test_registry(cleanup_fails=True)).run("EXP-001")
    assert rec.status == Status.FAIL and rec.cleanup["steps"][0]["outcome"] == "error"


def test_interrupt_is_error_and_cleanup_still_runs(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(
        catalogue_dir,
        operations="  - id: w\n    op: ws_note\n    args: {name: note}\n  - id: s\n    op: self_signal",
        assertions="  - id: a1\n    ref: w.name\n    check: present",
    )
    before = signal.getsignal(signal.SIGINT)
    rec = make_runner().run("EXP-001")
    assert rec.status == Status.ERROR and rec.interrupted and "SIGINT" in rec.reason
    assert rec.steps[1].outcome == "interrupted"
    assert rec.cleanup["verified"] and rec.cleanup["workspace"]["removed"]
    assert signal.getsignal(signal.SIGINT) is before  # handlers restored after the run
    assert result_json(rec.evidence_path)["interrupted"] is True


def test_evidence_write_failure_is_error(make_runner: MakeRunner, catalogue_dir: Path, tmp_path: Path) -> None:
    write_exp(catalogue_dir)
    (tmp_path / "evidence").write_text("a file, not a directory")
    rec = make_runner().run("EXP-001")
    assert rec.status == Status.ERROR and rec.evidence_error and rec.evidence_path is None


def test_run_ids_are_unique(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(catalogue_dir)
    runner = make_runner()
    ids = {runner.run("EXP-001").run_id for _ in range(5)}
    assert len(ids) == 5


def test_evidence_is_redacted(make_runner: MakeRunner, catalogue_dir: Path) -> None:
    write_exp(
        catalogue_dir,
        operations="  - id: w\n    op: ws_note\n    args: {name: note, text: testhost}",
        assertions="  - id: a1\n    ref: w.name\n    check: present",
    )
    path = Path(make_runner().run("EXP-001").evidence_path or "")
    for f in path.iterdir():
        text = f.read_text()
        assert "testhost" not in text and "/home/testuser" not in text, f.name
