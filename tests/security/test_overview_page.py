"""`linuxforge coverage --html`: the static overview is built only from verified evidence and stays inert.

End to end on disposable evidence: real runs (EXP-001, FLT-07) and a small real benchmark campaign, plus
bundles an attacker rewrote with recomputed checksums (integrity intact, content hostile) and one tampered
bundle (integrity broken). The page must escape everything, run only its own hashed script, link only to
run-ID-named bundle reports and count the tampered bundle as failing verification without linking it.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest
from tests.html_audit import HOSTILE, audit
from typer.testing import CliRunner

from linuxforge.cli import app
from linuxforge.evidence.overview import CSP, SCRIPT, SCRIPT_HASH
from linuxforge.evidence.verify import verify_bundle

pytestmark = pytest.mark.security
runner = CliRunner()
H = " | ".join(HOSTILE)


def _run(args: list[str]) -> dict:
    r = runner.invoke(app, [*args, "--json"])
    assert r.exit_code in (0, 1), r.output
    return json.loads(r.stdout)


def full_rewrite(p: Path, name: str, data: bytes, manifest_status: str | None = None) -> None:
    """Attacker who rewrites a record and recomputes the manifest's file list and SHA256SUMS."""
    (p / name).write_bytes(data)
    manifest = json.loads((p / "manifest.json").read_text())
    if manifest_status:
        manifest["status"] = manifest_status
    for f in manifest["files"]:
        f["sha256"] = hashlib.sha256((p / f["name"]).read_bytes()).hexdigest()
    (p / "manifest.json").write_text(json.dumps(manifest))
    names = sorted(f.name for f in p.iterdir() if f.name != "SHA256SUMS")
    (p / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((p / n).read_bytes()).hexdigest()}  {n}\n" for n in names))


@pytest.fixture(scope="module")
def evidence(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("overview") / "ev"
    ev = str(root)
    _run(["run", "EXP-001", "--evidence-dir", ev])
    fault = Path(_run(["fault", "FLT-07", "--evidence-dir", ev])["evidence"])
    _run(["benchmark", "BENCH-06", "--repeat", "3", "--warmups", "1", "--evidence-dir", ev])
    # A later FLT-07 run whose records were rewritten with hostile text (checksums recomputed: it verifies).
    hostile = Path(_run(["fault", "FLT-07", "--evidence-dir", ev])["evidence"])
    rec = json.loads((hostile / "recovery.json").read_text())
    for p in rec["phases"]:
        p["outcome"] = H if p["phase"] == "baseline" else p["outcome"]
    rec["probe"] = {"op": H}
    full_rewrite(hostile, "recovery.json", json.dumps(rec).encode())
    # An EXP-002 run turned into a FAIL with a hostile reason (manifest status rewritten too: it verifies).
    failed = Path(_run(["run", "EXP-002", "--evidence-dir", ev])["evidence"])
    res = json.loads((failed / "result.json").read_text())
    res["status"], res["reason"], res["name"] = "FAIL", H, H  # both also appear among the recent records
    full_rewrite(failed, "result.json", json.dumps(res).encode(), manifest_status="FAIL")
    # A tampered copy of the first fault run (integrity broken): never linked, counted as failing.
    tampered = root / "20990101T000000Z-deadbeef"
    shutil.copytree(fault, tampered)
    (tampered / "stdout.log").write_bytes(b"<script>tampered</script>")
    # A tampered copy of the campaign: reported, never counted or linked.
    campaign = next(p for p in (root / "benchmarks").iterdir() if (p / "campaign.json").is_file())
    bad_campaign = root / "benchmarks" / "20990101T000000Z-deadbeef"
    shutil.copytree(campaign, bad_campaign)
    (bad_campaign / "trials.csv").write_text("trial,phase,status\n")
    assert verify_bundle(hostile).ok and verify_bundle(failed).ok and not verify_bundle(tampered).ok
    return root


@pytest.fixture(scope="module")
def page(evidence: Path, tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, str]:
    out = tmp_path_factory.mktemp("site") / "overview.html"
    r = runner.invoke(app, ["coverage", "--evidence-dir", str(evidence), "--html", str(out)])
    assert r.exit_code == 0, r.output
    return out, out.read_text()


def test_overview_is_inert_escaped_and_runs_only_its_hashed_script(page: tuple[Path, str]) -> None:
    out, text = page
    a = audit(out.read_bytes(), CSP, overview=True)
    assert a.scripts == [SCRIPT] and SCRIPT_HASH in CSP
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in text and "{{ 7*7 }}" in text
    assert "<script>alert" not in text and "tampered</script>" not in text


def test_links_point_only_at_verified_run_reports(page: tuple[Path, str], evidence: Path) -> None:
    out, _ = page
    a = audit(out.read_bytes(), CSP, overview=True)
    hrefs = [v for k, v in a.attrs if k == "href" and v and not v.startswith("#")]  # the rest is in-page
    assert hrefs and all(h.endswith("/report.html") and ":" not in h for h in hrefs)
    assert not any("20990101T000000Z-deadbeef" in h for h in hrefs)  # the tampered bundle is never linked
    for h in hrefs:  # every link resolves to a report inside a bundle that verifies
        target = (out.parent / h).resolve()
        assert target.is_file() and verify_bundle(target.parent).ok


def test_counts_failures_and_tampering_honestly(page: tuple[Path, str]) -> None:
    _, text = page
    assert "1 failed the checksum check" in text
    assert "Needs attention" in text and "EXP-002" in text and "latest run FAIL" in text
    assert "integrity check failed" in text  # the scan problem is reported, not hidden


def test_recovery_and_benchmark_sections_come_from_the_records(page: tuple[Path, str]) -> None:
    _, text = page
    assert "FLT-07" in text and "Healthy baseline" in text
    assert "BENCH-06" in text and "File restoration" in text
    flat = " ".join(text.split())
    assert "last <strong>verified results</strong>, not the lab's current state" in flat  # never presented as live


def test_tampered_campaign_is_reported_and_not_counted(page: tuple[Path, str]) -> None:
    _, text = page
    flat = " ".join(text.split())
    assert "benchmarks/20990101T000000Z-deadbeef: integrity check failed" in flat
    assert "1 verified campaign in this evidence root" in flat
    assert "No qualifying downtime campaign" in flat  # three trials never qualify, so nothing is charted


def test_failed_run_is_listed_as_failed_among_the_recent_records(page: tuple[Path, str]) -> None:
    _, text = page
    recent = text.split('id="records"', 1)[1].split("</section>", 1)[0]
    assert "s-FAIL" in recent and "EXP-002" in recent and "20990101T000000Z-deadbeef" not in recent


def test_overview_refuses_overwrite_and_bundle_targets(evidence: Path, tmp_path: Path) -> None:
    out = tmp_path / "o.html"
    out.write_text("keep")
    r = runner.invoke(app, ["coverage", "--evidence-dir", str(evidence), "--html", str(out)])
    assert r.exit_code == 2 and out.read_text() == "keep"
    bundle = next(p for p in evidence.iterdir() if (p / "SHA256SUMS").is_file() and verify_bundle(p).ok)
    r = runner.invoke(app, ["coverage", "--evidence-dir", str(evidence), "--html", str(bundle / "o.html")])
    assert r.exit_code == 2 and not (bundle / "o.html").exists() and verify_bundle(bundle).ok
    r = runner.invoke(app, ["coverage", "--evidence-dir", str(evidence), "--html", str(tmp_path / "no" / "o.html")])
    assert r.exit_code == 3 and "cannot write" in r.output


def test_empty_evidence_root_renders_empty_states(tmp_path: Path) -> None:
    out = tmp_path / "o.html"
    r = runner.invoke(app, ["coverage", "--evidence-dir", str(tmp_path / "none"), "--html", str(out)])
    assert r.exit_code == 0, r.output
    text = out.read_text()
    audit(out.read_bytes(), CSP, overview=True)
    assert "No verified fault run" in text and "No verified benchmark campaign" in text
    assert "0 of 0 verify" in text
