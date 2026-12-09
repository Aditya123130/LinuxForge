"""What the redesigned reports *say* (docs/frontend/DESIGN_SYSTEM.md): truthful verdicts, failures first,
recovery never shown as successful unless restored, verified and cleaned up, charts drawn only from records."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from tests.conftest import REPO
from tests.html_audit import audit

from linuxforge.evidence import report as rep
from linuxforge.evidence.verify import verify_bundle

pytestmark = pytest.mark.unit

EXP035 = REPO / "docs/release/evidence/20261209T015709Z-598ef43b"
FLT01 = REPO / "docs/release/evidence/20261209T015711Z-88f7e9a2"
BENCH04 = REPO / "docs/day5/benchmarks/20261208T122918Z-2cda4439"


def _flat(html: bytes) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html.decode()).split())


def _verified(path: Path) -> dict[str, bytes]:
    if not path.is_dir():
        pytest.skip(f"tracked bundle not present: {path.name}")
    v = verify_bundle(path)
    assert v.ok, v.problems
    return v.contents


# ------------------------------------------------------------------------------- real tracked evidence
def test_real_lamp_run_report() -> None:
    html = rep.render_run_report(_verified(EXP035), "test")
    audit(html, rep.CSP)
    text = _flat(html)
    assert "EXP-035" in text and "LAMP over HTTPS" in text and "PASS" in text
    assert "16 of 16 passed" in text and "Cleanup verified" in text
    assert "What did not pass" not in text


def test_real_fault_run_report_recovery_rail_in_recorded_order() -> None:
    html = rep.render_run_report(_verified(FLT01), "test")
    audit(html, rep.CSP)
    text = _flat(html)
    order = ["Healthy baseline", "Fault injected and confirmed", "Fault detected", "Restoration, attempt 1",
             "Function verified", "Cleanup"]  # fmt: skip
    start = text.index("Healthy baseline")
    positions = [text.index(name, start) for name in order]
    assert positions == sorted(positions)  # timeline order, not alphabetical
    assert "The fault was detected, the service was restored and its function verified; cleanup verified." in text
    assert "1 of 3" in text  # attempts used of the recorded limit
    rec = json.loads(_verified(FLT01)["recovery.json"])
    outage = rec["timings_seconds"]["detection"] + rec["timings_seconds"]["restoration"]
    assert rep.fmt_seconds(outage) in text  # the outage is computed from the record, not invented


def test_real_campaign_report_chart_matches_trials_csv() -> None:
    files = _verified(BENCH04)
    html = rep.campaign_report_from_files(files, "html", "test")
    a = audit(html, rep.CSP)
    rows = [r for r in files["trials.csv"].decode().splitlines()[1:] if r]
    assert a.tags.count("circle") == len(rows) + 2  # one per trial, plus two legend swatches (no failed trial)
    summary = {s["metric"]: s for s in json.loads(files["campaign.json"])["summary"]}
    text = _flat(html)
    assert f"median {rep.fmt_value(summary['downtime_ms']['median'])}" in text
    assert f"P95 {rep.fmt_value(summary['downtime_ms']['p95'])}" in text
    assert "not zero" in text  # a truncated axis is always disclosed


# ------------------------------------------------------------------------------------- synthetic records
def _files(status: str = "PASS", *, recovered: bool = True, cleanup: bool = True, verify: bool = True,
           attempt_outcome: str = "restored") -> dict[str, bytes]:  # fmt: skip
    phases = [
        {"phase": "baseline", "outcome": "healthy", "duration_s": 0.01, "start_offset_s": 0},
        {"phase": "inject_confirm", "outcome": "confirmed", "duration_s": 0.2, "start_offset_s": 0.01},
        {"phase": "detect", "outcome": "detected", "duration_s": 0.001, "start_offset_s": 0.21},
        {"phase": "recover_attempt_1", "outcome": attempt_outcome, "duration_s": 1.5, "start_offset_s": 0.211},
    ]
    if verify:
        phases.append({"phase": "verify", "outcome": "ok", "duration_s": 0.02, "start_offset_s": 1.711})
    result = {"experiment": "FLT-99", "name": "Synthetic", "status": status, "reason": "synthetic",
              "run_id": "20990101T000000Z-00000000", "backend": "native", "cleanup_verified": cleanup,
              "started_at": "2099-01-01T00:00:00Z", "finished_at": "2099-01-01T00:00:02Z", "interrupted": False,
              "steps": [{"id": "s1", "op": "x", "outcome": "ok", "duration_ms": 1, "subprocesses": 0, "error": None}],
              "phases": [{"phase": "CREATED", "at": "2099-01-01T00:00:00Z"},
                         {"phase": "CLEANUP", "at": "2099-01-01T00:00:01Z"},
                         {"phase": "FINALIZED", "at": "2099-01-01T00:00:02Z"}]}  # fmt: skip
    assertions = {"assertions": [
        {"id": "ok_one", "ref": "a", "check": "equals", "expected": 1, "observed": 1, "outcome": "pass",
         "mandatory": True, "reason": "equal"},
        {"id": "broken_one", "ref": "b", "check": "equals", "expected": 1, "observed": 2,
         "outcome": "pass" if status == "PASS" else "fail", "mandatory": True, "reason": "differs"},
    ]}  # fmt: skip
    recovery = {"applicable": True, "detected": True, "recovered": recovered, "attempts_used": 1,
                "limits": {"max_attempts": 3}, "probe": {"op": "probe_op"}, "phases": phases,
                "timings_seconds": {"detection": 0.001, "restoration": 1.5, "cleanup": 0.1}}  # fmt: skip
    return {"result.json": json.dumps(result).encode(), "assertions.json": json.dumps(assertions).encode(),
            "recovery.json": json.dumps(recovery).encode(),
            "cleanup.json": json.dumps({"verified": cleanup, "problems": []}).encode()}  # fmt: skip


def test_fail_is_prominent_and_failures_come_first() -> None:
    html = rep.render_run_report(_files("FAIL"), "test")
    audit(html, rep.CSP)
    text = _flat(html)
    assert "What did not pass" in text and "broken_one" in text
    assert text.index("broken_one") < text.index("ok_one")  # failing assertion listed first
    assert 'class="bad"' in html.decode()


@pytest.mark.parametrize(
    ("kw", "headline"),
    [
        ({"recovered": False, "verify": False, "attempt_outcome": "still_down"},
         "Recovery is not complete: the service was not restored and verified."),
        ({"cleanup": False}, "The service was restored and verified, but cleanup was not verified"),
        ({"verify": False}, "Recovery is not complete"),
    ],
)  # fmt: skip
def test_recovery_is_never_shown_as_successful_when_it_was_not(kw: dict, headline: str) -> None:
    html = rep.render_run_report(_files("FAIL", **kw), "test")
    text = _flat(html)
    assert headline in text
    assert "the service was restored and its function verified; cleanup verified" not in text
    assert 'class="k-bad"' in html.decode()  # the failing phase is marked, not drawn as a healthy segment


def test_missing_verification_is_drawn_as_not_reached() -> None:
    text = _flat(rep.render_run_report(_files("FAIL", recovered=False, verify=False), "test"))
    assert "not reached: service not restored" in text


def test_lifecycle_is_in_recorded_order() -> None:
    text = _flat(rep.render_run_report(_files(), "test"))
    assert text.index("Validate") < text.index("Clean up")


def test_display_rounding() -> None:
    assert rep.fmt_value(2170.66) == "2,170.7"
    assert rep.fmt_value(52.4) == "52.40"
    assert rep.fmt_value(1.3) == "1.300"
    assert rep.fmt_value(True) == "True" and rep.fmt_value(float("nan")) == "nan" and rep.fmt_value(None) == ""
    assert rep.fmt_seconds(2.123) == "2.12 s" and rep.fmt_seconds(0.0123) == "12.3 ms"


def test_campaign_chart_marks_warmups_and_failures_distinctly() -> None:
    trials = "trial,phase,status,run_id,downtime_ms,reason\n1,warmup,PASS,r,5,\n1,measured,PASS,r,6,\n" \
             "2,measured,FAIL,r,9,boom\n3,measured,PASS,r,7,\n"  # fmt: skip
    summary = [{"metric": "downtime_ms", "unit": "ms", "n": 2, "median": 6.5, "min": 6, "max": 7, "p95": 6.95}]
    html = rep.render_campaign_report({"status": "FAIL", "warmups": 1, "trials": 3, "failed_trials": 1}, summary,
                                      "test", trials.encode()).decode()  # fmt: skip
    assert html.count('<circle class="w"') == 2  # one point plus its legend swatch
    assert html.count('<circle class="f"') == 2
    assert "measured trial 2 (FAIL): 9.000 ms" in html


def test_campaign_without_headline_metric_says_so() -> None:
    html = rep.render_campaign_report(
        {"status": "PASS"},
        [{"metric": "other", "unit": "x", "n": 1}],
        "test",
        b"trial,phase,status,run_id,other,reason\n1,measured,PASS,r,1,\n",
    ).decode()
    assert "No headline metric" in html and "<circle" not in html.split("<h2>Summary")[0]
