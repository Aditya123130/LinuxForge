"""CLI paths not reached by the main CLI tests: human output, lab/cleanup/benchmark error handling and
exit codes (CLI-03..CLI-20). Lab and Docker objects are replaced by fakes: nothing touches a daemon."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from typer.testing import CliRunner

import linuxforge.cli as cli
from linuxforge.cli import app
from linuxforge.core.errors import LinuxForgeError, OperationError, SafetyViolation
from linuxforge.core.status import ExitCode, Status
from linuxforge.core.workspace import Workspace, default_state_dir

runner = CliRunner()


# ------------------------------------------------------------------------------------------- lab
class FakeLab:
    fail_up: Exception | None = None
    fail_down: Exception | None = None
    fail_status: Exception | None = None
    verified = True
    torn_down = False

    def __init__(self) -> None:
        self._last_logs = "web: AH00558 could not start\x1b[2J"

    def up(self, timeout: int) -> dict[str, Any]:
        if self.fail_up:
            raise self.fail_up
        plan = {"https_port": 18002, "http_port": 18000, "ssh_port": 18003,
                "frontend_subnet": "10.213.7.0/24", "backend_subnet": "10.213.8.0/24"}  # fmt: skip
        return {"lab_id": "L1", "ready": {"web": 1.5, "ssh": 2.0}, "plan": plan}

    def down(self) -> dict[str, Any]:
        if self.fail_down:
            raise self.fail_down
        return {"compose_down_ok": self.verified, "removed_by_label": ["linuxforge-web-1"],
                "remaining": [] if self.verified else ["linuxforge-db-1"], "verified": self.verified}  # fmt: skip

    def status(self) -> dict[str, Any]:
        if self.fail_status:
            raise self.fail_status
        return {"up": True, "state": {"lab_id": "L1"}, "containers": [{"name": "linuxforge-web-1", "state": "running"}],
                "networks": [{"name": "linuxforge_frontend"}]}  # fmt: skip

    def port_bindings(self) -> list[dict[str, Any]]:
        return [{"container": "linuxforge-web-1", "port": "8443/tcp", "host_ip": "127.0.0.1", "host_port": 18002}]


@pytest.fixture
def lab(monkeypatch: pytest.MonkeyPatch) -> type[FakeLab]:
    import linuxforge.lab.environment as env

    class L(FakeLab):
        pass

    monkeypatch.setattr(env, "Lab", L)
    return L


def test_lab_up_human_and_json(lab: type[FakeLab]) -> None:
    r = runner.invoke(app, ["lab", "up"])
    assert r.exit_code == 0 and "lab L1 is up (ready in 2.0s)" in r.stdout and "127.0.0.1:18002" in r.stdout
    assert json.loads(runner.invoke(app, ["lab", "up", "--json"]).stdout)["ok"] is True


def test_lab_up_failures(lab: type[FakeLab]) -> None:
    lab.fail_up = SafetyViolation("subnet collides with a host route")
    assert runner.invoke(app, ["lab", "up"]).exit_code == ExitCode.BLOCKED
    lab.fail_up = OperationError("web not ready")
    lab.torn_down = True  # a partial lab was created and removed again
    r = runner.invoke(app, ["lab", "up"])
    assert r.exit_code == ExitCode.ERROR and "torn down again" in r.stderr
    assert "AH00558" in r.stderr and "\x1b" not in r.stderr  # container logs are shown inert
    r = runner.invoke(app, ["lab", "up", "--json"])
    assert r.exit_code == ExitCode.ERROR and json.loads(r.stdout)["ok"] is False


@pytest.mark.regression
def test_d7_def_002_refused_lab_up_does_not_claim_a_teardown(lab: type[FakeLab]) -> None:
    """A second `lab up` is refused before anything is created; the running lab is untouched, so the
    message must not say it was torn down (D7-DEF-002)."""
    lab.fail_up = OperationError("a LinuxForge lab is already up (run `linuxforge lab down` first)")
    r = runner.invoke(app, ["lab", "up"])
    assert r.exit_code == ExitCode.ERROR
    assert "lab up refused" in r.stderr and "torn down" not in r.stderr


def test_lab_down_and_status(lab: type[FakeLab]) -> None:
    r = runner.invoke(app, ["lab", "down"])
    assert r.exit_code == 0 and "removed by label: linuxforge-web-1" in r.stdout and "verified clean: True" in r.stdout
    lab.verified = False
    r = runner.invoke(app, ["lab", "down"])
    assert r.exit_code == ExitCode.FAIL and "still present: linuxforge-db-1" in r.stderr
    assert json.loads(runner.invoke(app, ["lab", "down", "--json"]).stdout)["verified"] is False
    lab.fail_down = OperationError("compose missing")
    assert runner.invoke(app, ["lab", "down"]).exit_code == ExitCode.ERROR
    r = runner.invoke(app, ["lab", "status"])
    assert r.exit_code == 0 and "lab up: True (lab L1)" in r.stdout and "-> 127.0.0.1:18002" in r.stdout
    assert json.loads(runner.invoke(app, ["lab", "status", "--json"]).stdout)["ports"][0]["host_port"] == 18002
    lab.fail_status = OperationError("daemon gone")
    assert runner.invoke(app, ["lab", "status"]).exit_code == ExitCode.ERROR


@pytest.mark.parametrize(
    "args", [["lab", "status"], ["cleanup"], ["run", "EXP-001"], ["run", "--suite", "smoke", "--dry-run"]]
)
def test_root_and_usage_refusals(args: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    if "--dry-run" in args:
        assert runner.invoke(app, args).exit_code == ExitCode.USAGE
        return
    monkeypatch.setattr(cli, "running_as_root", lambda: True)
    r = runner.invoke(app, args)
    assert r.exit_code == ExitCode.BLOCKED and "root" in r.stderr


# --------------------------------------------------------------------------------------- cleanup
class FakeBackend:
    fail: Exception | None = None
    failed: tuple[str, ...] = ()

    def __init__(self, run_id: str) -> None:
        if self.fail:
            raise self.fail

    def list_owned(self, run_id: str | None = None) -> list[dict[str, str]]:
        return [{"name": "lf-x-1", "id": "a", "labels": "", "state": "exited"}]

    def cleanup(self) -> dict[str, Any]:
        return {"removed": ["lf-x-1"], "failed": list(self.failed), "remaining": [], "verified": not self.failed}


@pytest.fixture
def backend(monkeypatch: pytest.MonkeyPatch) -> type[FakeBackend]:
    import linuxforge.backends.docker as dk

    class B(FakeBackend):
        pass

    monkeypatch.setattr(dk, "DockerBackend", B)
    return B


def test_cleanup_dry_run_then_apply(backend: type[FakeBackend]) -> None:
    ws = Workspace.create(default_state_dir(), "20261209T000000Z-0000c1ea")
    ws.write_file("left", b"x")
    import os

    os.close(ws.fd)  # simulate a killed run: the workspace stays behind with its marker
    r = runner.invoke(app, ["cleanup", "--dry-run"])
    assert r.exit_code == 0 and "would remove: 20261209T000000Z-0000c1ea" in r.stdout and "lf-x-1" in r.stdout
    r = runner.invoke(app, ["cleanup"])
    assert r.exit_code == 0 and "removed: 20261209T000000Z-0000c1ea" in r.stdout and not ws.root.exists()
    backend.failed = ("lf-x-1: cannot remove",)
    r = runner.invoke(app, ["cleanup", "--json"])
    assert r.exit_code == ExitCode.FAIL and json.loads(r.stdout)["ok"] is False
    r = runner.invoke(app, ["cleanup"])
    assert r.exit_code == ExitCode.FAIL and "problem: lf-x-1: cannot remove" in r.stderr


def test_cleanup_without_docker_is_reported_as_skipped(backend: type[FakeBackend]) -> None:
    backend.fail = SafetyViolation("context 'rootless' is not configured")
    data = json.loads(runner.invoke(app, ["cleanup", "--json"]).stdout)
    assert data["ok"] is True and "not configured" in data["docker"]["skipped"]


def test_docker_residue_check(backend: type[FakeBackend]) -> None:
    assert cli._docker_residue(["r1"]) == ["container lf-x-1 of run r1 still present"]
    backend.fail = OSError("docker not installed")
    assert cli._docker_residue(["r1"])[0].startswith("docker residue check failed")


# ------------------------------------------------------------------------------------- benchmark
def test_benchmark_list_and_usage_errors() -> None:
    r = runner.invoke(app, ["benchmark", "--list"])
    assert r.exit_code == 0 and "BENCH-01" in r.stdout and "planned" in r.stdout
    assert runner.invoke(app, ["benchmark", "--list", "BENCH-01"]).exit_code == ExitCode.USAGE
    assert runner.invoke(app, ["benchmark"]).exit_code == ExitCode.USAGE
    assert runner.invoke(app, ["benchmark", "BENCH-77"]).exit_code == ExitCode.USAGE
    assert runner.invoke(app, ["benchmark", "BENCH-01", "--repeat", "0"]).exit_code == ExitCode.USAGE
    from linuxforge.benchmarking.campaign import PLANNED_ONLY

    planned = next(iter(PLANNED_ONLY))
    r = runner.invoke(app, ["benchmark", planned])
    assert r.exit_code == ExitCode.USAGE and "planned but not implemented" in r.stderr


def test_benchmark_human_output_and_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import linuxforge.benchmarking.campaign as bench

    def fake(bid: str, reg: Any, root: Path, *, trials: int, warmups: int, progress: Any) -> Any:
        progress(SimpleNamespace(phase="measured", index=1, status="PASS", values={"total_ms": 1.5}, reason=""))
        summary = [{"metric": "total_ms", "unit": "ms", "n": 1, "median": 1.5, "min": 1.5, "max": 1.5, "p95": 1.5}]
        return SimpleNamespace(bench_id=bid, status=Status.PASS, path=root / "c",
                               record={"title": "t", "qualifying_text": "q", "summary": summary})  # fmt: skip

    monkeypatch.setattr(bench, "run_campaign", fake)
    r = runner.invoke(
        app, ["benchmark", "BENCH-01", "--repeat", "1", "--warmups", "0", "--evidence-dir", str(tmp_path)]
    )
    assert r.exit_code == 0 and "BENCH-01 t: PASS - q" in r.stdout and "total_ms" in r.stdout
    assert "measured   1 PASS" in r.stderr

    def broken(*a: Any, **kw: Any) -> Any:
        raise LinuxForgeError("evidence root not writable")

    monkeypatch.setattr(bench, "run_campaign", broken)
    assert runner.invoke(app, ["benchmark", "BENCH-01"]).exit_code == ExitCode.ERROR


# -------------------------------------------------------------------- run, list, report, history, main
def test_run_human_output_with_failures_and_history_error(tmp_path: Path) -> None:
    from linuxforge.core.history import default_history_path

    db = default_history_path()
    db.parent.mkdir(parents=True, exist_ok=True)
    db.write_bytes(b"not a database" * 64)
    r = runner.invoke(app, ["run", "EXP-002", "--evidence-dir", str(tmp_path / "ev")])
    assert r.exit_code == 0 and "cleanup verified: True" in r.stdout and "history not recorded:" in r.stderr
    r = runner.invoke(app, ["run", "EXP-002", "--dry-run"])
    assert r.exit_code == 0 and "would run" in r.stdout


def test_run_fault_scenario_human_shows_recovery_timings(tmp_path: Path) -> None:
    r = runner.invoke(app, ["fault", "FLT-07", "--evidence-dir", str(tmp_path / "ev")])
    assert r.exit_code == 0, r.stdout + r.stderr
    assert "recovery: detected=True recovered=True" in r.stdout and "restoration=" in r.stdout


def test_suite_human_output(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "--suite", "smoke", "--evidence-dir", str(tmp_path / "ev")])
    assert r.exit_code == 0 and "counts: PASS=" in r.stdout


def test_list_and_doctor_with_an_invalid_definition(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "system").mkdir()
    (tmp_path / "system/EXP-001.yaml").write_text("schema_version: 1\nid: EXP-001\nshell: rm -rf /\n")
    monkeypatch.setenv("LINUXFORGE_CATALOG", str(tmp_path))
    r = runner.invoke(app, ["list"])
    assert r.exit_code == 0 and "EXP-001: " in r.stderr
    assert cli._current_definition_sha256("EXP-001") is None


def test_history_human_table(tmp_path: Path) -> None:
    runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(tmp_path / "ev")])
    r = runner.invoke(app, ["history"])
    assert r.exit_code == 0 and "EXP-001" in r.stdout and "verified" in r.stdout


def test_report_rejects_unknown_format_and_missing_bundle(tmp_path: Path) -> None:
    assert runner.invoke(app, ["report", str(tmp_path), "--format", "pdf"]).exit_code == ExitCode.USAGE
    assert runner.invoke(app, ["report", str(tmp_path / "none")]).exit_code == ExitCode.USAGE


def test_main_turns_ctrl_c_into_the_interrupted_exit_code(monkeypatch: pytest.MonkeyPatch) -> None:
    def interrupted() -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "app", interrupted)
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == ExitCode.INTERRUPTED


def _fake_record(**kw: Any) -> Any:
    rec = SimpleNamespace(
        experiment_id="EXP-001", experiment_name="n", status=Status.ERROR, run_id="r", reason="step failed",
        plan=[], assertions=[SimpleNamespace(id="a1", outcome="fail", reason="expected 1")],
        steps=[SimpleNamespace(id="s1", outcome="error", error="OperationError: boom [/x]")],
        recovery={}, cleanup={"applicable": False}, evidence_path=None, evidence_error="disk full",
        interrupted=False,
    )  # fmt: skip
    rec.__dict__.update(kw)
    return rec


def test_run_human_output_for_an_errored_record(monkeypatch: pytest.MonkeyPatch) -> None:
    import linuxforge.core.lifecycle as lifecycle

    monkeypatch.setattr(lifecycle.Runner, "run", lambda self, exp_id, dry_run=False: _fake_record())
    monkeypatch.setattr(cli, "_record_history", lambda rec, *a: None)
    r = runner.invoke(app, ["run", "EXP-001"])
    assert r.exit_code == ExitCode.ERROR
    assert "FAIL a1: expected 1" in r.stdout and "step s1: error: OperationError: boom [/x]" in r.stdout
    assert "evidence error: disk full" in r.stderr


@pytest.mark.parametrize(("exc", "code"), [(LinuxForgeError("x"), ExitCode.ERROR)])
def test_run_lifecycle_exceptions_map_to_exit_codes(exc: Exception, code: int, monkeypatch: pytest.MonkeyPatch) -> None:
    import linuxforge.core.lifecycle as lifecycle

    def boom(self: Any, exp_id: str, dry_run: bool = False) -> Any:
        raise exc

    monkeypatch.setattr(lifecycle.Runner, "run", boom)
    assert runner.invoke(app, ["run", "EXP-001"]).exit_code == code


def test_run_definition_error_from_the_lifecycle_is_a_usage_error(monkeypatch: pytest.MonkeyPatch) -> None:
    import linuxforge.core.lifecycle as lifecycle
    from linuxforge.core.errors import DefinitionError

    def boom(self: Any, exp_id: str, dry_run: bool = False) -> Any:
        raise DefinitionError("bad", "t.yaml")

    monkeypatch.setattr(lifecycle.Runner, "run", boom)
    assert runner.invoke(app, ["run", "EXP-001"]).exit_code == ExitCode.USAGE


def test_suite_unknown_and_human_residue(monkeypatch: pytest.MonkeyPatch) -> None:
    assert runner.invoke(app, ["run", "--suite", "no-such-suite"]).exit_code == ExitCode.USAGE
    import linuxforge.core.suites as suites

    res = SimpleNamespace(
        interrupted=False, status=Status.FAIL, suite_run_id="S1", residue=["container lf-1 of run r still present"],
        members=[{"experiment": "EXP-001", "status": "PASS", "run_id": "r", "reason": "", "history_error": "locked"}],
        counts=lambda: {"PASS": 1}, to_dict=lambda: {},
    )  # fmt: skip
    monkeypatch.setattr(suites, "run_suite", lambda *a, **kw: res)
    r = runner.invoke(app, ["run", "--suite", "smoke"])
    assert r.exit_code == ExitCode.FAIL and "residue: container lf-1" in r.stderr
    assert "history not recorded for EXP-001: locked" in r.stderr
