"""CLI behaviour and exit codes (CLI-01.., ADR-10). Runs in-process via Typer's CliRunner."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from linuxforge import __version__
from linuxforge.cli import app

pytestmark = pytest.mark.cli
runner = CliRunner()


def test_help_lists_day1_commands() -> None:
    r = runner.invoke(app, ["--help"])
    assert r.exit_code == 0
    for cmd in ("doctor", "list", "inspect", "run", "verify-evidence", "cleanup", "history"):
        assert cmd in r.stdout


def test_version() -> None:
    r = runner.invoke(app, ["--version"])
    assert r.exit_code == 0 and r.stdout.strip() == f"linuxforge {__version__}"


def test_list_json() -> None:
    r = runner.invoke(app, ["list", "--json"])
    rows = json.loads(r.stdout)
    assert r.exit_code == 0 and len(rows) == 60
    states = {row["id"]: row["state"] for row in rows}
    assert states["EXP-001"] == states["EXP-002"] == states["EXP-009"] == "implemented"
    assert states["EXP-060"] == states["EXP-047"] == "implemented"
    assert sum(v == "implemented" for v in states.values()) == 36
    assert states["EXP-030"] == states["EXP-021"] == "planned"  # Day 3 lab; storage waits for authorization


def test_inspect_json() -> None:
    r = runner.invoke(app, ["inspect", "EXP-002", "--json"])
    info = json.loads(r.stdout)
    assert (
        r.exit_code == 0 and info["valid"] and [s["op"] for s in info["steps"]] == ["read_kernel_identity", "run_uname"]
    )
    assert all(s["side_effect"] == "read_only" for s in info["steps"])


@pytest.mark.parametrize(
    "cmd", [["inspect", "EXP-030"], ["inspect", "EXP-999"], ["run", "EXP-030"], ["inspect", "../../etc/passwd"]]
)
def test_unknown_experiments_exit_2(cmd: list[str]) -> None:
    r = runner.invoke(app, cmd)
    assert r.exit_code == 2 and "unknown" in r.stderr


def test_invalid_definition_exit_2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "system").mkdir()
    (tmp_path / "system/EXP-001.yaml").write_text("schema_version: 1\nid: EXP-001\nshell: rm -rf /\n")
    monkeypatch.setenv("LINUXFORGE_CATALOG", str(tmp_path))
    r = runner.invoke(app, ["run", "EXP-001"])
    assert r.exit_code == 2 and "invalid definition" in r.stderr


def test_dry_run_exit_0_and_writes_nothing(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "EXP-001", "--dry-run", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    out = json.loads(r.stdout)
    assert r.exit_code == 0 and out["status"] == "SKIP" and out["plan"][0]["op"] == "read_os_release"
    assert not (tmp_path / "ev").exists()


def test_run_then_verify_then_tamper(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "EXP-002", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    out = json.loads(r.stdout)
    assert r.exit_code == 0 and out["status"] == "PASS" and out["cleanup_verified"] is True
    bundle = out["evidence"]
    v = runner.invoke(app, ["verify-evidence", bundle, "--json"])
    assert v.exit_code == 0 and json.loads(v.stdout)["ok"] is True
    with open(os.path.join(bundle, "metrics.csv"), "a") as fh:
        fh.write("forged,1,ms\n")
    v = runner.invoke(app, ["verify-evidence", bundle])
    assert v.exit_code == 1 and "INVALID" in v.stdout and "metrics.csv" in v.stdout


def test_verify_missing_path_exit_2(tmp_path: Path) -> None:
    assert runner.invoke(app, ["verify-evidence", str(tmp_path / "nope")]).exit_code == 2


def test_root_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("linuxforge.cli.running_as_root", lambda: True)
    for cmd in (["run", "EXP-001"], ["cleanup", "--no-docker"]):
        r = runner.invoke(app, cmd)
        assert r.exit_code == 5 and "root" in r.stderr


def test_cleanup_only_owned_workspaces(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from linuxforge.core.workspace import Workspace, default_state_dir

    state = default_state_dir()
    ws = Workspace.create(state, "20261208T000000Z-0000abcd")
    ws.write_file("a", b"1")
    foreign = state / "work" / "not-ours"
    foreign.mkdir()
    r = runner.invoke(app, ["cleanup", "--no-docker", "--dry-run", "--json"])
    assert r.exit_code == 0 and json.loads(r.stdout)["workspaces"] == [{"path": ws.root.name, "action": "would remove"}]
    assert ws.root.exists()
    r = runner.invoke(app, ["cleanup", "--no-docker", "--json"])
    assert r.exit_code == 0 and not ws.root.exists() and foreign.exists()


def test_doctor_json_no_docker() -> None:
    r = runner.invoke(app, ["doctor", "--json", "--no-docker"])
    data = json.loads(r.stdout)
    assert r.exit_code == 0 and {c["name"] for c in data["checks"]} >= {"linux", "kernel", "selinux_enabled"}
    assert not any(c["name"].startswith("docker") for c in data["checks"])


@pytest.mark.parametrize(
    ("cmd", "expected"),
    [
        (["list"], "36 implemented"),
        (["inspect", "EXP-001"], "read_os_release"),
        (["run", "EXP-002", "--dry-run"], "would run operation uname"),
        (["doctor", "--no-docker"], "never runs an experiment"),
        (["cleanup", "--no-docker", "--dry-run"], "workspaces: 0 found"),
    ],
)
def test_human_output(cmd: list[str], expected: str) -> None:
    r = runner.invoke(app, cmd)
    assert r.exit_code == 0 and expected in r.stdout


def test_human_run_and_verify(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(tmp_path)])
    assert r.exit_code == 0 and "PASS" in r.stdout and "cleanup verified: True" in r.stdout
    bundle = next(tmp_path.iterdir())
    v = runner.invoke(app, ["verify-evidence", str(bundle)])
    assert v.exit_code == 0 and v.stdout.startswith("OK")


def test_module_entry_point() -> None:
    import subprocess
    import sys

    r = subprocess.run(
        [sys.executable, "-m", "linuxforge", "--version"], capture_output=True, text=True, timeout=60, check=False
    )
    assert r.returncode == 0 and r.stdout.strip() == f"linuxforge {__version__}"


def test_doctor_previously_verified_only_from_intact_pass_bundles(tmp_path: Path) -> None:
    ev = tmp_path / "ev"
    first = json.loads(runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(ev), "--json"]).stdout)
    second = json.loads(runner.invoke(app, ["run", "EXP-002", "--evidence-dir", str(ev), "--json"]).stdout)
    (Path(second["evidence"]) / "stdout.log").write_text("tampered")
    data = json.loads(runner.invoke(app, ["doctor", "--no-docker", "--json", "--evidence-dir", str(ev)]).stdout)
    verified = {c["name"]: c for c in data["checks"] if c["kind"] == "verified"}
    assert verified["previously_verified:EXP-001"]["detail"].startswith(f"PASS bundle {first['run_id']}")
    assert verified["previously_verified:EXP-001"]["state"] == "available"
    assert "matches current definition" in verified["previously_verified:EXP-001"]["detail"]
    assert "previously_verified:EXP-002" not in verified  # tampered bundle is never counted
    assert verified["evidence_scan"]["state"] == "limited"


@pytest.mark.regression
def test_doctor_marks_evidence_stale_when_definition_changes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """D1-DEF-005: a PASS bundle must not certify a definition that changed after the run."""
    import shutil

    from linuxforge.core.catalogue import catalogue_root

    cat = tmp_path / "cat"
    shutil.copytree(catalogue_root(), cat)
    monkeypatch.setenv("LINUXFORGE_CATALOG", str(cat))
    ev = tmp_path / "ev"
    assert runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(ev), "--json"]).exit_code == 0
    definition = cat / "system" / "EXP-001.yaml"
    definition.write_text(definition.read_text() + "# edited after the run\n")
    data = json.loads(runner.invoke(app, ["doctor", "--no-docker", "--json", "--evidence-dir", str(ev)]).stdout)
    check = next(c for c in data["checks"] if c["name"] == "previously_verified:EXP-001")
    assert check["state"] == "limited"
    assert "STALE: definition changed since this run" in check["detail"]


def test_runs_are_recorded_and_history_is_queryable(tmp_path: Path) -> None:
    ev = tmp_path / "ev"
    first = json.loads(runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(ev), "--json"]).stdout)
    assert first["history_error"] is None
    runner.invoke(app, ["run", "EXP-002", "--dry-run", "--evidence-dir", str(ev)])  # dry runs are not history
    rows = json.loads(runner.invoke(app, ["history", "--json"]).stdout)["runs"]
    assert [r["run_id"] for r in rows] == [first["run_id"]]
    assert rows[0]["status"] == "PASS" and rows[0]["evidence_path"] == first["evidence"]
    assert json.loads(runner.invoke(app, ["history", "--json", "--status", "fail"]).stdout)["runs"] == []


@pytest.mark.parametrize("args", [["--limit", "0"], ["--limit", "5000"], ["--status", "GREAT"]])
def test_history_usage_errors(args: list[str]) -> None:
    assert runner.invoke(app, ["history", *args]).exit_code == 2


def test_unusable_history_never_changes_the_run_result(tmp_path: Path) -> None:
    from linuxforge.core.history import default_history_path

    db = default_history_path()
    db.parent.mkdir(parents=True, exist_ok=True)
    db.write_bytes(b"not a database" * 64)
    r = runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    data = json.loads(r.stdout)
    assert r.exit_code == 0 and data["status"] == "PASS" and "unusable" in data["history_error"]
    assert runner.invoke(app, ["history"]).exit_code == 3


def test_suite_and_all_from_the_cli(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "--suite", "smoke", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    data = json.loads(r.stdout)
    assert r.exit_code == 0 and data["status"] == "PASS" and data["residue"] == []
    assert [m["experiment"] for m in data["members"]] == ["EXP-001", "EXP-002", "EXP-009"]
    rows = json.loads(runner.invoke(app, ["history", "--json", "--suite-run", data["suite_run_id"]]).stdout)["runs"]
    assert len(rows) == 3


@pytest.mark.parametrize(
    "args", [["run"], ["run", "EXP-001", "--all"], ["run", "--suite", "smoke", "--all"], ["run", "--all", "--dry-run"]]
)
def test_run_selection_usage_errors(args: list[str]) -> None:
    assert runner.invoke(app, args).exit_code == 2


# ---------------------------------------------------------------- Day 4: fault scenarios (CLI-11)
def test_fault_list_json_shows_the_fixed_plan() -> None:
    r = runner.invoke(app, ["fault", "--list", "--json"])
    assert r.exit_code == 0
    rows = {e["id"]: e for e in json.loads(r.stdout)}
    assert sorted(rows) == [f"FLT-{n:02d}" for n in range(1, 11)]
    assert {i for i, e in rows.items() if e["state"] == "implemented"} >= {
        "FLT-01",
        "FLT-02",
        "FLT-06",
        "FLT-07",
        "FLT-10",
    }
    assert all(e["error"] is None for e in rows.values())


def test_fault_human_list_states_it_is_not_a_verification_claim() -> None:
    r = runner.invoke(app, ["fault", "--list"])
    assert r.exit_code == 0 and "not a claim" in r.stdout


@pytest.mark.parametrize(
    "args", [["fault"], ["fault", "EXP-001"], ["fault", "--list", "FLT-07"], ["fault", "--list", "--dry-run"]]
)
def test_fault_usage_errors(args: list[str]) -> None:
    assert runner.invoke(app, args).exit_code == 2


def test_fault_unknown_or_planned_id_exit_2() -> None:
    assert runner.invoke(app, ["fault", "FLT-99"]).exit_code == 2
    assert runner.invoke(app, ["fault", "FLT-05"]).exit_code == 2  # planned, no definition


def test_fault_dry_run_lists_the_recovery_plan(tmp_path: Path) -> None:
    r = runner.invoke(app, ["fault", "flt-07", "--dry-run", "--evidence-dir", str(tmp_path / "ev")])
    assert r.exit_code == 0
    for kind in ("probe recovery.probe", "fault recovery.fault", "recover recovery.recover", "verify after"):
        assert f"would run {kind}" in r.stdout
    assert not (tmp_path / "ev").exists()


def test_fault_run_writes_recovery_evidence(tmp_path: Path) -> None:
    r = runner.invoke(app, ["fault", "FLT-07", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    data = json.loads(r.stdout)
    assert r.exit_code == 0 and data["status"] == "PASS" and data["cleanup_verified"] is True
    rec = data["recovery"]
    assert rec["executed"] and rec["detected"] and rec["recovered"] and rec["attempts_used"] == 1
    assert {"confirmation", "detection", "restoration"} <= set(rec["timings_seconds"])
    bundle = Path(data["evidence"])
    stored = json.loads((bundle / "recovery.json").read_text())
    assert stored["recovered"] is True and "cleanup" in stored["timings_seconds"]
    metrics = (bundle / "metrics.csv").read_text().splitlines()
    for name in ("confirmation", "detection", "restoration", "cleanup"):
        assert any(line.startswith(f"recovery.{name},") and line.endswith(",ms") for line in metrics), name
    assert runner.invoke(app, ["verify-evidence", str(bundle)]).exit_code == 0


def test_human_fault_run_prints_recovery_line(tmp_path: Path) -> None:
    r = runner.invoke(app, ["fault", "FLT-06", "--evidence-dir", str(tmp_path)])
    assert r.exit_code == 0 and "recovery: detected=True recovered=True attempts=1" in r.stdout


# ---------------------------------------------------------------- Day 5: coverage (CLI-15)
def test_coverage_counts_only_intact_current_evidence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ev = tmp_path / "ev"
    empty = json.loads(runner.invoke(app, ["coverage", "--json", "--evidence-dir", str(ev)]).stdout)
    assert empty["totals"]["experiment"]["planned"] == 60 and empty["totals"]["fault"]["planned"] == 10
    assert empty["totals"]["experiment"]["implemented"] >= 34 and empty["totals"]["fault"]["implemented"] >= 5
    assert empty["totals"]["experiment"]["verified_here"] == 0 and empty["totals"]["fault"]["verified_here"] == 0

    run1 = json.loads(runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(ev), "--json"]).stdout)
    runner.invoke(app, ["fault", "FLT-07", "--evidence-dir", str(ev)])
    data = json.loads(runner.invoke(app, ["coverage", "--json", "--evidence-dir", str(ev)]).stdout)
    by_id = {i["id"]: i for i in data["items"]}
    assert by_id["EXP-001"]["verified_here"] and by_id["EXP-001"]["verified_run"] == run1["run_id"]
    assert by_id["FLT-07"]["verified_here"] and not by_id["EXP-002"]["verified_here"]
    assert data["totals"]["experiment"]["verified_here"] == 1 and data["totals"]["fault"]["verified_here"] == 1
    syl = {r["id"]: r for r in data["syllabus"]}
    assert all("EXP-001" in syl[s]["verified_by"] for s in by_id["EXP-001"]["syllabus"])
    assert "not full coverage" in data["totals"]["syllabus"]["caveat"]

    (Path(run1["evidence"]) / "result.json").write_text("{}")  # tampered: no longer counts
    data = json.loads(runner.invoke(app, ["coverage", "--json", "--evidence-dir", str(ev)]).stdout)
    assert not {i["id"]: i for i in data["items"]}["EXP-001"]["verified_here"] and data["scan_problems"]

    monkeypatch.setattr("linuxforge.evidence.coverage.definition_sha256", lambda raw: "0" * 64)
    data = json.loads(runner.invoke(app, ["coverage", "--json", "--evidence-dir", str(ev)]).stdout)
    flt = {i["id"]: i for i in data["items"]}["FLT-07"]
    assert not flt["verified_here"] and "definition changed since this run" in flt["stale"]


def test_coverage_human_output(tmp_path: Path) -> None:
    r = runner.invoke(app, ["coverage", "--evidence-dir", str(tmp_path)])
    assert r.exit_code == 0 and "experiments: planned 60" in r.stdout and "faults: planned 10" in r.stdout
    s = runner.invoke(app, ["coverage", "--syllabus", "--evidence-dir", str(tmp_path)])
    assert s.exit_code == 0 and "syllabus IDs referenced" in s.stdout


@pytest.mark.regression
def test_hrd_025_hostile_bundle_names_cannot_crash_or_drive_the_terminal(tmp_path: Path) -> None:
    """Rich markup in a SHA256SUMS entry used to raise MarkupError (traceback); an ESC sequence in a
    file name used to reach the terminal raw. Both are now inert, escaped text."""
    r = runner.invoke(app, ["run", "EXP-002", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    bundle = Path(json.loads(r.stdout)["evidence"])
    with open(bundle / "SHA256SUMS", "a") as fh:
        fh.write("0" * 64 + "  [/x]\n")
    (bundle / "e\x1b[2Jz[bold]‮").write_text("x")
    v = runner.invoke(app, ["verify-evidence", str(bundle)])
    assert v.exception is None or isinstance(v.exception, SystemExit), v.exception
    assert v.exit_code == 1 and "INVALID" in v.stdout and "[/x]" in v.stdout
    (bundle / "SHA256SUMS").write_text((bundle / "SHA256SUMS").read_text().replace("0" * 64 + "  [/x]\n", ""))
    v = runner.invoke(app, ["verify-evidence", str(bundle)])
    assert v.exit_code == 1 and "\x1b" not in v.stdout and "‮" not in v.stdout
    assert "e\\x1b[2Jz[bold]\\u202e" in v.stdout


@pytest.mark.regression
def test_hrd_025_clean_and_styled_helpers() -> None:
    from linuxforge.cli import SafeTable, clean, styled

    assert clean("ok\ttab\nline") == "ok\ttab\nline"
    assert clean("\x1b]0;title\x07\r\x9b⁦") == "\\x1b]0;title\\x07\\x0d\\x9b\\u2066"
    text = styled(("FAIL", "red"), " [/oops] \x1b[31m")
    assert text.plain == "FAIL [/oops] \\x1b[31m" and text.spans[0].style == "red"
    t = SafeTable(title="t \x1b[2J")
    t.add_column("a")
    t.add_row("[bold]x\x1b")
    assert str(t.title) == "t \\x1b[2J" and t.columns[0]._cells[0].plain == "[bold]x\\x1b"
