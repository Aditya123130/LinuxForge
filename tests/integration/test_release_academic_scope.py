"""Academic deliverables must stay outside software qualification."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from tests.conftest import REPO


@pytest.mark.parametrize("report_exists", [False, True])
def test_g7_academic_check_never_reads_or_qualifies_a_private_report(tmp_path: Path, report_exists: bool) -> None:
    if report_exists:
        report = tmp_path / "docs/report/LinuxForge_Academic_Report.md"
        report.parent.mkdir(parents=True)
        report.write_text("Private owner material, not software evidence")
    script = REPO / "scripts/g7_verify.sh"
    if not script.exists():
        pytest.skip("G7 is a source-checkout release helper, not an sdist runtime asset")
    source = script.read_text()
    verdict = source.split("verdict() {", 1)[1].split("\n}\n", 1)[0]
    section = source.split('echo; echo "== A19 academic report"', 1)[1].split(
        'echo; echo "== A20 live demo rehearsal"', 1
    )[0]
    result = subprocess.run(
        [
            "bash",
            "-c",
            "set -eu\nFAIL=0\nCOND=0\nverdict() {"
            + verdict
            + "\n}\n"
            + section
            + '\nprintf "fail=%s condition=%s\\n" "$FAIL" "$COND"',
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, result.stderr
    assert "A19: CONDITION" in result.stdout
    assert "outside the public software release" in result.stdout
    assert "fail=0 condition=1" in result.stdout
    assert "A19: PASS" not in result.stdout
    assert result.stderr == ""
