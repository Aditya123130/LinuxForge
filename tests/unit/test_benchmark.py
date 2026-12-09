"""Benchmark campaigns (BENCH-*, BM-01...10, EVD-008, CLI-12): statistics, trial retention, evidence."""

from __future__ import annotations

import csv
import io
import json
import os
import signal
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from typer.testing import CliRunner

from linuxforge.benchmarking import campaign as bench
from linuxforge.cli import app
from linuxforge.core.status import Status
from linuxforge.evidence.verify import verify_bundle
from linuxforge.operations import default_registry

pytestmark = pytest.mark.unit
cli = CliRunner()


# ---------------------------------------------------------------- statistics (BM-06)
def test_nearest_rank_percentiles() -> None:
    xs = [float(i) for i in range(30, 0, -1)]  # unsorted input
    assert bench.percentile_nearest_rank(xs, 0.95) == 29.0  # ceil(0.95 * 30) = 29th value
    assert bench.percentile_nearest_rank(xs, 0.5) == 15.0
    assert bench.percentile_nearest_rank([7.0], 0.95) == 7.0
    assert bench.summarise(xs) == {"n": 30, "median": 15.5, "min": 1.0, "max": 30.0, "p95": 29.0}


def test_p99_is_refused_below_100_observations() -> None:
    with pytest.raises(ValueError, match="refusing P99 from 30"):
        bench.percentile_nearest_rank(range(30), 0.99)
    assert bench.percentile_nearest_rank(range(1, 101), 0.99) == 99
    for bad in (0, -0.1, 1.5):
        with pytest.raises(ValueError):
            bench.percentile_nearest_rank([1.0], bad)
    with pytest.raises(ValueError, match="no observations"):
        bench.percentile_nearest_rank([], 0.5)


# ---------------------------------------------------------------- campaign engine with a scripted runner
class ScriptedRunner:
    """Returns PASS records with plausible phases/timings, except for the scripted statuses."""

    def __init__(self, statuses: dict[int, Status] | None = None, interrupt_at: int | None = None) -> None:
        self.calls = 0
        self.statuses = statuses or {}
        self.interrupt_at = interrupt_at

    def run(self, exp_id: str) -> Any:
        self.calls += 1
        status = self.statuses.get(self.calls, Status.PASS)
        timings = {"confirmation": 0.001, "detection": 0.002, "restoration": 0.05, "cleanup": 0.001}
        return SimpleNamespace(
            run_id=f"20261208T000000Z-{self.calls:08x}", status=status, reason=f"scripted {status.value}",
            interrupted=self.calls == self.interrupt_at, evidence_path=None,
            phases=[{"phase": "EXECUTING", "t": 1.0}, {"phase": "ASSERTING", "t": 1.004}],
            recovery={"timings_seconds": timings} if status == Status.PASS else {},
        )  # fmt: skip


def _campaign(tmp_path: Path, bench_id: str, runner: ScriptedRunner, **kw: Any) -> bench.CampaignResult:
    return bench.run_campaign(bench_id, default_registry(), tmp_path / "ev", runner_factory=lambda _: runner, **kw)  # type: ignore[arg-type,return-value]


def _rows(res: bench.CampaignResult) -> list[dict[str, str]]:
    assert res.path is not None
    return list(csv.DictReader(io.StringIO((res.path / "trials.csv").read_text())))


def test_qualifying_campaign_keeps_warmups_out_of_the_summary(tmp_path: Path) -> None:
    res = _campaign(tmp_path, "BENCH-03", ScriptedRunner())
    assert res.status == Status.PASS and res.record["qualifying"] is True
    rows = _rows(res)
    assert [r["phase"] for r in rows].count("warmup") == 3 and [r["phase"] for r in rows].count("measured") == 30
    summary = {s["metric"]: s for s in res.record["summary"]}
    assert summary["downtime_ms"]["n"] == 30 and summary["downtime_ms"]["median"] == pytest.approx(52.0)
    assert {"confirmation_ms", "detection_ms", "restoration_ms", "cleanup_ms", "cpu_self_ms"} <= set(summary)
    assert "p99" not in json.dumps(res.record["summary"]).lower()
    assert res.record["downtime_resolution_seconds"] == 0.2  # FLT-02 poll interval, stated
    assert res.path is not None and verify_bundle(res.path).ok


def test_failed_trials_are_kept_and_make_the_campaign_fail(tmp_path: Path) -> None:
    runner = ScriptedRunner({5: Status.FAIL, 10: Status.ERROR})  # calls 1-3 are warm-ups
    res = _campaign(tmp_path, "BENCH-06", runner)
    assert res.status == Status.FAIL and res.record["failed_trials"] == 2 and not res.record["qualifying"]
    rows = _rows(res)
    assert len(rows) == 33 and sorted(r["status"] for r in rows if r["status"] != "PASS") == ["ERROR", "FAIL"]
    assert next(s for s in res.record["summary"] if s["metric"] == "detection_ms")["n"] == 28


def test_blocked_first_trial_stops_the_campaign_honestly(tmp_path: Path) -> None:
    res = _campaign(tmp_path, "BENCH-04", ScriptedRunner({1: Status.BLOCKED}))
    assert res.status == Status.BLOCKED and len(res.trials) == 1 and res.record["summary"] == []
    assert res.path is not None and verify_bundle(res.path).status == "BLOCKED"


def test_interrupt_stops_and_is_an_error(tmp_path: Path) -> None:
    res = _campaign(tmp_path, "BENCH-01", ScriptedRunner(interrupt_at=6))
    assert res.status == Status.ERROR and "interrupted" in res.record["reason"] and len(res.trials) == 6


class InterruptingRunner(ScriptedRunner):
    """Raises KeyboardInterrupt at call N, as a Ctrl-C between two runs (outside the runner's guard) does."""

    def run(self, exp_id: str) -> Any:
        if self.calls + 1 == self.interrupt_at:
            self.calls += 1
            raise KeyboardInterrupt
        return super().run(exp_id)


@pytest.mark.regression
def test_d5_def_001_interrupt_outside_a_run_still_writes_the_campaign(tmp_path: Path) -> None:
    res = _campaign(tmp_path, "BENCH-06", InterruptingRunner(interrupt_at=5))
    assert res.status == Status.ERROR and "outside a run" in res.record["reason"]
    assert len(res.trials) == 4 and res.path is not None and verify_bundle(res.path).ok
    assert not res.record["qualifying"]


class SigtermRunner(ScriptedRunner):
    def run(self, exp_id: str) -> Any:
        if self.calls + 1 == self.interrupt_at:
            self.calls += 1
            os.kill(os.getpid(), signal.SIGTERM)  # handled as an interrupt while the campaign runs
            time.sleep(1)  # not reached: the campaign's handler raises first
        return super().run(exp_id)


@pytest.mark.regression
def test_d5_def_001_sigterm_between_runs_is_an_interrupt_and_the_handler_is_restored(tmp_path: Path) -> None:
    before = signal.getsignal(signal.SIGTERM)
    res = _campaign(tmp_path, "BENCH-06", SigtermRunner(interrupt_at=2))
    assert res.status == Status.ERROR and "outside a run" in res.record["reason"] and len(res.trials) == 1
    assert signal.getsignal(signal.SIGTERM) is before


def test_short_campaign_is_never_called_qualifying(tmp_path: Path) -> None:
    res = _campaign(tmp_path, "BENCH-01", ScriptedRunner(), trials=5, warmups=1)
    assert res.status == Status.PASS and res.record["qualifying"] is False
    assert "NOT a qualifying campaign" in res.record["qualifying_text"]
    overhead = next(s for s in res.record["summary"] if s["metric"] == "executing_ms")
    assert overhead["median"] == pytest.approx(4.0)


def test_campaign_tampering_is_detected(tmp_path: Path) -> None:
    res = _campaign(tmp_path, "BENCH-06", ScriptedRunner(), trials=2, warmups=0)
    assert res.path is not None
    csv_path = res.path / "trials.csv"
    csv_path.write_text(csv_path.read_text().replace("PASS", "FAIL", 1))
    assert not verify_bundle(res.path).ok


def test_environment_record_has_no_identity(tmp_path: Path) -> None:
    import getpass
    import socket

    env = json.dumps(bench.environment("native"))
    assert socket.gethostname() not in env and getpass.getuser() not in env
    assert '"logical_cpus"' in env and '"Jinja2"' in env


def test_bounds_are_enforced(tmp_path: Path) -> None:
    for kw in ({"trials": 0}, {"trials": 201}, {"warmups": -1}, {"warmups": 11}):
        with pytest.raises(ValueError):
            _campaign(tmp_path, "BENCH-01", ScriptedRunner(), **kw)


# ---------------------------------------------------------------- real runs (small, native)
@pytest.mark.integration
def test_real_file_restoration_campaign(tmp_path: Path) -> None:
    res = bench.run_campaign("BENCH-06", default_registry(), tmp_path / "ev", trials=2, warmups=1)
    assert res.status == Status.PASS, res.record["reason"]
    assert res.path is not None and verify_bundle(res.path).ok
    trial_dir = res.path.parent / f"{res.campaign_id}-trials"
    assert len([p for p in trial_dir.iterdir() if p.is_dir()]) == 3
    assert all(verify_bundle(p).ok for p in trial_dir.iterdir() if p.is_dir())


@pytest.mark.integration
def test_real_report_generation_campaign(tmp_path: Path) -> None:
    res = bench.run_campaign("BENCH-08", default_registry(), tmp_path / "ev", trials=2, warmups=0)
    assert res.status == Status.PASS and res.record["setup"]["status"] == "PASS"
    assert {s["metric"] for s in res.record["summary"]} >= {"verify_ms", "render_ms", "report_bytes"}


# ---------------------------------------------------------------- CLI
@pytest.mark.cli
def test_benchmark_cli(tmp_path: Path) -> None:
    rows = json.loads(cli.invoke(app, ["benchmark", "--list", "--json"]).stdout)
    states = {r["id"]: r["state"] for r in rows}
    assert states["BENCH-07"] == "planned" and sum(v == "implemented" for v in states.values()) == 7
    bad = (["benchmark"], ["benchmark", "BENCH-99"], ["benchmark", "BENCH-07"], ["benchmark", "--list", "BENCH-01"],
           ["benchmark", "BENCH-01", "--repeat", "0"], ["benchmark", "BENCH-01", "--warmups", "11"])  # fmt: skip
    for args in bad:
        assert cli.invoke(app, args).exit_code == 2, args
    r = cli.invoke(app, ["benchmark", "bench-06", "--repeat", "2", "--warmups", "0", "--json",
                         "--evidence-dir", str(tmp_path)])  # fmt: skip
    data = json.loads(r.stdout)
    assert r.exit_code == 0 and data["status"] == "PASS" and data["qualifying"] is False
    rep = cli.invoke(app, ["report", data["path"], "--format", "json"])
    assert rep.exit_code == 0 and json.loads(rep.stdout)["kind"] == "campaign"
    assert cli.invoke(app, ["verify-evidence", data["path"]]).exit_code == 0


class _HostileReasonRunner(ScriptedRunner):
    def run(self, exp_id: str) -> Any:
        rec = super().run(exp_id)
        rec.reason = ['=HYPERLINK("http://example.invalid","x")', "+1+1", "-2", "@SUM(A1)", "\tx", "ok"][
            (self.calls - 1) % 6
        ]
        return rec


@pytest.mark.regression
def test_hrd_024_trials_csv_neutralises_spreadsheet_formulas_and_keeps_raw_text(tmp_path: Path) -> None:
    res = _campaign(tmp_path, "BENCH-03", _HostileReasonRunner(), trials=5, warmups=1)
    reasons = [r["reason"] for r in _rows(res)]
    assert reasons[:5] == ['\'=HYPERLINK("http://example.invalid","x")', "'+1+1", "'-2", "'@SUM(A1)", "'\tx"]
    assert reasons[5] == "ok"
    raw = [t["reason"] for t in res.record["trial_records"]]
    assert raw[0].startswith("=HYPERLINK") and raw[2] == "-2"  # the unmodified text is kept in campaign.json
    assert res.path is not None and verify_bundle(res.path).ok
    assert bench.csv_text_cell("12.5") == "12.5" and bench.csv_text_cell("") == ""
