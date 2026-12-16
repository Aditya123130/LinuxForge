"""What the redesigned pages may claim: a step is drawn as reached only when its record says so, missing data is never
shown as success, checksum claims need a check, and the overview charts use comparable, qualifying campaigns only."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import REPO
from tests.html_audit import audit
from typer.testing import CliRunner

from linuxforge.cli import app
from linuxforge.evidence import overview
from linuxforge.evidence import report as rep

pytestmark = pytest.mark.unit
FLT01 = REPO / "docs/evidence/runs/20261209T015711Z-88f7e9a2"
PHASES = [
    {"phase": "baseline", "outcome": "healthy", "duration_s": 0.01, "start_offset_s": 0},
    {"phase": "inject_confirm", "outcome": "confirmed", "duration_s": 0.2, "start_offset_s": 0.01},
    {"phase": "detect", "outcome": "detected", "duration_s": 0.04, "start_offset_s": 0.21},
    {"phase": "recover_attempt_1", "outcome": "restored", "duration_s": 1.5, "start_offset_s": 0.25},
    {"phase": "verify", "outcome": "ok", "duration_s": 0.25, "start_offset_s": 1.75},
]


def _rec(phases: list[dict[str, Any]], *, recovered: bool = True, cleaned: bool = True) -> dict[str, Any]:
    return rep._recovery({"phases": phases, "detected": True, "recovered": recovered, "attempts_used": 1,
                          "limits": {"max_attempts": 3}, "timings_seconds": {"cleanup": 0.1}},
                         {"verified": cleaned})  # fmt: skip


def _flat(html: bytes) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<style>.*?</style>", " ", html.decode())).split())


def _kinds(rec: dict[str, Any]) -> list[str]:
    return [s["kind"] for s in rec["flow"]]


# ------------------------------------------------------------------------------------------ recovery flow
def test_flow_of_a_complete_recovery_counts_from_the_injection() -> None:
    rec = _rec(PHASES)
    assert _kinds(rec) == ["inject", "detect", "restore", "verify", "clean"]
    assert [s["at"] for s in rec["flow"]] == ["t = 0", "t = 240.0 ms", "t = 1.74 s", "t = 1.99 s", "took 100.0 ms"]
    assert rec["span"] == "Fault injection to verified function: 1.99 s"
    assert "attempt 1 of 3" in rec["flow"][2]["note"]


def test_flow_of_a_failed_restoration_stays_failed() -> None:
    failed = [*PHASES[:3], {**PHASES[3], "outcome": "still_down"}]
    rec = _rec(failed, recovered=False)
    assert _kinds(rec) == ["inject", "detect", "bad", "bad", "clean"]
    assert [s["name"] for s in rec["flow"]][2:4] == ["Not restored", "Not verified"]
    assert rec["flow"][3]["at"] == "not reached"
    assert rec["span"] == "No complete recovery was recorded" and not rec["complete"]


def test_verify_outcome_alone_does_not_make_a_recovery_verified() -> None:
    assert _kinds(_rec(PHASES, recovered=False))[3] == "bad"


def test_unverified_cleanup_is_never_drawn_as_done() -> None:
    step = _rec(PHASES, cleaned=False)["flow"][4]
    assert step["kind"] == "bad" and step["name"] == "Cleanup not verified" and step["note"] == "NOT verified"


@pytest.mark.parametrize("broken", [None, "soon", True, float("nan"), -5])
def test_missing_or_absurd_times_are_not_invented(broken: Any) -> None:
    rec = _rec([{**p, "start_offset_s": broken, "duration_s": broken} for p in PHASES])
    assert all(s["at"] != "t = 0" or broken == -5 for s in rec["flow"])
    assert "recorded" in rec["span"]  # "Recovery time not recorded"; never a computed number
    assert not re.search(r"\d+(\.\d+)? m?s", rec["span"])


def test_no_phases_at_all_is_not_a_recovery() -> None:
    rec = _rec([])
    assert _kinds(rec)[:4] == ["bad"] * 4 and not rec["complete"]


# --------------------------------------------------------------------------------- claims on the run report
def _bundle(tmp_path: Path) -> Path:
    r = CliRunner().invoke(app, ["run", "EXP-001", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    assert r.exit_code == 0, r.output
    return Path(json.loads(r.stdout)["evidence"])


def test_only_the_verifying_command_claims_matching_checksums(tmp_path: Path) -> None:
    bundle = _bundle(tmp_path)
    inside = _flat((bundle / "report.html").read_bytes())
    assert "Not checked here" in inside and "Checksums match" not in inside
    out = tmp_path / "r.html"
    assert CliRunner().invoke(app, ["report", str(bundle), "-o", str(out)]).exit_code == 0
    shown = _flat(out.read_bytes())
    assert "Checksums match" in shown and "integrity, not authorship" in shown
    assert "They do not prove who wrote it" in shown and "They do not prove who wrote it" in inside
    sums = dict(reversed(line.split("  ")) for line in (bundle / "SHA256SUMS").read_text().splitlines())
    assert all(sums[n] in shown for n in ("result.json", "assertions.json", "manifest.json"))  # the real digests


def test_run_without_a_fault_says_not_applicable(tmp_path: Path) -> None:
    html = (_bundle(tmp_path) / "report.html").read_bytes()
    audit(html, rep.CSP)
    text = _flat(html)
    assert "Not applicable No fault was injected in this run." in text
    assert '<a href="#recovery">' not in html.decode()  # no navigation to a section that is not there
    assert "Identify the running Linux distribution" in text  # the definition's own description


def test_empty_bundle_claims_nothing() -> None:
    html = rep.render_run_report({}, "1")
    audit(html, rep.CSP)
    text = _flat(html)
    assert "ERROR" in text and "0 of 0" in text and "not verified" in text
    assert text.count("not recorded") >= 4 and "PASS" not in text


def test_older_record_is_labelled_historical() -> None:
    def page(recorded: str) -> str:
        result = {"status": "PASS", "provenance": {"tool_version": recorded}}
        return _flat(rep.render_run_report({"result.json": json.dumps(result).encode()}, "1.0.0"))

    assert "This is a historical record: LinuxForge 1.0.0.dev1 recorded it" in page("1.0.0.dev1")
    assert "historical" not in page("1.0.0")
    env = {"linuxforge": {"tool_version": "1.0.0.dev1"}}
    campaign = _flat(rep.render_campaign_report({"status": "PASS", "environment": env}, [], "1.0.0"))
    assert "These are historical measurements" in campaign and "They are not fresh timings" in campaign


def test_times_with_and_without_a_zone_are_not_compared() -> None:
    assert rep._duration({"started_at": "2026-01-01T00:00:00", "finished_at": "2026-01-01T00:00:01Z"}) == "not recorded"


# ------------------------------------------------------------------------------------------ overview data
def _campaign(bench: str, run_id: str, median: float | None, **kw: Any) -> dict[str, Any]:
    return {"bench_id": bench, "title": bench, "run_id": run_id, "qualifying": True, "metric": "downtime_ms",
            "unit": "ms", "median_v": median, "median": f"{median} ms", "context": "same", **kw}  # fmt: skip


def test_downtime_chart_uses_only_the_latest_qualifying_downtime_campaigns() -> None:
    bars = overview._downtime_bars([
        _campaign("B1", "1", 900.0), _campaign("B1", "2", 100.0), _campaign("B2", "1", 50.0),
        _campaign("B3", "1", 9000.0, qualifying=False), _campaign("B4", "1", 9000.0, metric="overhead_ms"),
        _campaign("B5", "1", 9000.0, unit="s"), _campaign("B6", "1", None),
    ])  # fmt: skip
    assert bars is not None
    assert [r["title"] for r in bars["rows"]] == ["B1", "B2"] and not bars["mixed"]
    assert bars["ticks"] == ["25", "50", "75", "100"]  # a linear axis from zero
    assert [float(r["grow"]) for r in bars["rows"]] == [1000.0, 500.0]


def test_downtime_chart_discloses_different_contexts_and_empty_data() -> None:
    bars = overview._downtime_bars([_campaign("B1", "1", 3.0), _campaign("B2", "1", 2.0, context="other")])
    assert bars is not None and bars["mixed"]
    assert overview._downtime_bars([]) is None and overview._downtime_bars([_campaign("B1", "1", 0.0)]) is None


def test_card_never_counts_stale_or_unverified_items_as_verified() -> None:
    card = overview._card("x", "flask", {"implemented": 36, "planned": 60, "verified_here": 1, "stale_here": 30})
    assert card["percent"] == "60%" and card["note"] == "1 verified here, 30 stale"
    assert [(p["cls"], p["grow"]) for p in card["meter"]] == [
        ("b-ok", "1"), ("b-stale", "30"), ("b-impl", "5"), ("rest", "24")]  # fmt: skip


def test_summary_is_one_bounded_sentence() -> None:
    assert overview._summary("Report the kernel.\n  Then more.") == "Report the kernel."
    long = overview._summary("word " * 200)
    assert len(long) <= overview.MAX_SUMMARY and long.endswith("…")


# ---- malformed records (checksum-valid, but not what LinuxForge writes) never crash a page
@pytest.mark.parametrize("applicable", [1.5, "yes", [1], None])
def test_a_recovery_record_without_a_true_applicable_flag_still_renders(applicable: Any) -> None:
    files = {f.name: f.read_bytes() for f in FLT01.iterdir()}
    files["recovery.json"] = json.dumps({**json.loads(files["recovery.json"]), "applicable": applicable}).encode()
    page = rep.render_run_report(files, "1.0.0").decode()
    assert '<a href="#recovery">' not in page


def test_lifecycle_times_with_and_without_a_zone_are_not_subtracted() -> None:
    phases = [{"phase": "CREATED", "at": "2026-12-09T01:02:03"}, {"phase": "EXECUTING", "at": "2026-12-09T01:02:04Z"}]
    assert rep._lifecycle(phases) == ([], "")


@pytest.mark.parametrize("metric", [["downtime_ms"], {"a": 1}, None])
def test_a_campaign_metric_that_is_not_text_still_renders(metric: Any) -> None:
    page = rep.render_campaign_report({"bench_id": "BENCH-X", "status": "PASS"}, [{"metric": metric, "n": 1}], "1.0.0")
    assert b"BENCH-X" in page
