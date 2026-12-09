"""HTML report safety (EVD-011, EVD-015): untrusted evidence text is always escaped, nothing executes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from tests.html_audit import HOSTILE, Audit, audit
from typer.testing import CliRunner

from linuxforge.cli import app
from linuxforge.evidence.report import CSP, render_campaign_report, render_run_report
from linuxforge.evidence.verify import verify_bundle

pytestmark = pytest.mark.security
runner = CliRunner()


def _audit(html: bytes) -> Audit:
    return audit(html, CSP)


def _hostile_files() -> dict[str, bytes]:
    h = " | ".join(HOSTILE)
    result = {
        "experiment": "EXP-001", "name": h, "status": "FAIL", "reason": h, "run_id": h, "backend": h,
        "started_at": h, "finished_at": h, "cleanup_verified": True, "interrupted": False,
        "requirements": HOSTILE, "syllabus": HOSTILE, "status_semantics": h,
        "steps": [{"id": h, "op": h, "outcome": h, "duration_ms": h, "subprocesses": h, "error": h}],
        "phases": [{"phase": h, "at": h}, {"phase": "CREATED", "at": "2026-12-09T00:00:00Z"},
                   {"phase": h, "at": "2026-12-09T00:00:01Z"}, {"phase": "FINALIZED", "at": h}, h, 7],
        "provenance": {"git_commit": h, "git_dirty": h, "definition_sha256": h, "tool_version": h},
    }  # fmt: skip
    assertions = {"assertions": [{"id": h, "ref": h, "check": h, "expected": HOSTILE, "observed": {"k": h},
                                  "outcome": h, "mandatory": False, "reason": h}]}  # fmt: skip
    recovery = {"applicable": True, "detected": h, "recovered": h, "attempts_used": h, "reason": h,
                "timings_seconds": {h: 0.5, "detection": "1e308", "restoration": float("inf")},
                "limits": {"max_attempts": h}, "probe": {"op": h},
                "phases": [{"phase": h, "outcome": h, "duration_s": h, "start_offset_s": h},
                           {"phase": "recover_attempt_" + h, "outcome": "restored", "duration_s": 1e308},
                           {"phase": "detect", "outcome": h, "duration_s": -5}, h, None]}  # fmt: skip
    return {
        "result.json": json.dumps(result).encode(),
        "assertions.json": json.dumps(assertions).encode(),
        "recovery.json": json.dumps(recovery).encode(),
        "cleanup.json": json.dumps({"verified": False, "problems": HOSTILE}).encode(),
        "environment.json": json.dumps({h: h, "nested": {h: HOSTILE}}).encode(),
        "metrics.csv": ("metric,value,unit\n" + "\n".join(f'"{x}",1,"{x}"' for x in HOSTILE) + "\n").encode(),
        "experiment.yaml": h.encode(),
        "stdout.log": h.encode(),
        "stderr.log": ("\n".join(HOSTILE) + "\x00\xff").encode("utf-8", errors="surrogateescape"),
    }


def test_every_untrusted_field_is_escaped() -> None:
    html = render_run_report(_hostile_files(), "1.0.0.dev1")
    _audit(html)
    text = html.decode()
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in text
    assert "{{ 7*7 }}" in text and ">49<" not in text and " 49 " not in text  # data is never a template
    assert "not recorded" in text  # absurd or non-numeric durations are never drawn or computed with


def test_unknown_status_cannot_inject_a_css_class() -> None:
    files = _hostile_files()
    r = json.loads(files["result.json"])
    r["status"] = 'PASS" onclick="x'
    files["result.json"] = json.dumps(r).encode()
    a = _audit(render_run_report(files, "1"))
    assert ("class", "badge s-ERROR lg") in a.attrs
    assert not any(v and "onclick" in v for _, v in a.attrs if _ == "class")


def test_corrupt_records_still_render_safely() -> None:
    html = render_run_report({"result.json": b"{not json", "metrics.csv": b"\xff\xfe<script>"}, "1")
    _audit(html)


def test_large_logs_are_truncated_for_display_only() -> None:
    files = _hostile_files()
    files["stdout.log"] = b"A" * 200_000
    text = render_run_report(files, "1").decode()
    assert "display truncated" in text and text.count("A" * 1000) < 200


def test_campaign_report_escapes_too() -> None:
    h = " ".join(HOSTILE)
    campaign = {"bench_id": h, "title": h, "status": "PASS", "qualifying_text": h, "campaign_id": h, "target": h,
                "warmups": 3, "trials": 30, "failed_trials": 0, "started_at": h, "finished_at": h,
                "method": HOSTILE, "limitations": HOSTILE, "environment": {h: h}}  # fmt: skip
    summary = [
        {"metric": h, "unit": h, "n": 30, "median": h, "min": 1, "max": 2, "p95": h},
        {"metric": "downtime_ms", "unit": h, "n": h, "median": float("nan"), "min": -1, "max": 1e308, "p95": 2},
    ]
    trials = (
        "trial,phase,status,run_id,downtime_ms,reason\n"
        + "".join(f'{i},"{x}","{x}","{x}",{i}.5,"{x}"\n' for i, x in enumerate(HOSTILE, start=1))
        + "1,measured,PASS,x,nan,\n2,measured,PASS,x,inf,\n3,measured,PASS,x,-1e308,\n4,warmup,PASS,x,1,\n"
    )
    html = render_campaign_report(campaign, summary, "1", trials.encode())
    a = _audit(html)
    assert any(t == "circle" for t in a.tags)  # the hostile rows still plot as points, as text-only tooltips
    assert b"&lt;script&gt;" in html and b"{{ 7*7 }}" in html


def test_campaign_report_without_trials_or_numbers_renders_an_empty_state() -> None:
    html = render_campaign_report({"status": "PASS"}, [], "1", b"\xff\xfe")
    a = _audit(html)
    assert "circle" not in a.tags and b"No trials were recorded" in html


# ---------------------------------------------------------------- end to end through the runner and CLI
def test_new_bundles_carry_a_checksummed_report(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    bundle = Path(json.loads(r.stdout)["evidence"])
    assert verify_bundle(bundle).ok
    _audit((bundle / "report.html").read_bytes())
    assert "report.html" in (bundle / "SHA256SUMS").read_text()


def test_report_command_html_json_and_refusals(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "EXP-002", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    bundle = Path(json.loads(r.stdout)["evidence"])
    out = tmp_path / "view.html"
    assert runner.invoke(app, ["report", str(bundle), "-o", str(out)]).exit_code == 0
    _audit(out.read_bytes())
    assert runner.invoke(app, ["report", str(bundle), "-o", str(out)]).exit_code == 2  # never overwrites
    assert runner.invoke(app, ["report", str(bundle), "-o", str(bundle / "x.html")]).exit_code == 2
    assert runner.invoke(app, ["report", str(bundle), "--format", "pdf"]).exit_code == 2
    j = runner.invoke(app, ["report", str(bundle), "--format", "json"])
    data = json.loads(j.stdout)
    assert j.exit_code == 0 and data["kind"] == "run" and data["status"] == "PASS"
    assert verify_bundle(bundle).ok  # rendering never modifies the bundle


@pytest.mark.regression
def test_d5_def_002_report_into_a_missing_directory_is_a_clean_error(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "EXP-002", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    bundle = Path(json.loads(r.stdout)["evidence"])
    res = runner.invoke(app, ["report", str(bundle), "-o", str(tmp_path / "no" / "such" / "view.html")])
    assert res.exit_code == 3, res.output
    assert "cannot write" in res.output and not (tmp_path / "no").exists()


def test_report_refuses_a_tampered_bundle(tmp_path: Path) -> None:
    r = runner.invoke(app, ["run", "EXP-001", "--evidence-dir", str(tmp_path / "ev"), "--json"])
    bundle = Path(json.loads(r.stdout)["evidence"])
    (bundle / "stdout.log").write_bytes(b"<script>tampered</script>")
    res = runner.invoke(app, ["report", str(bundle)])
    assert res.exit_code == 1 and "INVALID" in res.stdout and "<script>" not in res.stdout
