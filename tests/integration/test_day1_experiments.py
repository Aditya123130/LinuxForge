"""EXP-001 and EXP-002 executed for real on this host through the production registry."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from linuxforge.core.lifecycle import Runner
from linuxforge.core.status import Status
from linuxforge.evidence.verify import verify_bundle
from linuxforge.operations import default_registry

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("exp_id", ["EXP-001", "EXP-002"])
def test_real_run_passes_with_verified_evidence(tmp_path: Path, exp_id: str) -> None:
    rec = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=tmp_path / "state").run(exp_id)
    assert rec.status == Status.PASS, (rec.reason, [a.to_dict() for a in rec.assertions if a.outcome == "fail"])
    rep = verify_bundle(Path(rec.evidence_path or ""))
    assert rep.ok and rep.status == "PASS"


def test_exp002_matches_the_running_kernel(tmp_path: Path) -> None:
    rec = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=tmp_path / "state").run("EXP-002")
    outputs = {s.id: s.outputs for s in rec.steps}
    u = os.uname()
    assert outputs["kernel"]["release"] == u.release and outputs["uname"]["machine"] == u.machine
    log = (Path(rec.evidence_path or "") / "stdout.log").read_text()
    assert "argv=['uname', '-s', '-r', '-m']" in log


def test_exp001_reports_this_distribution(tmp_path: Path) -> None:
    rec = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=tmp_path / "state").run("EXP-001")
    out = rec.steps[0].outputs
    from linuxforge.core.capabilities import read_os_release

    assert out["id"] == (read_os_release().get("ID") or "linux")
    assessed = json.loads((Path(rec.evidence_path or "") / "assertions.json").read_text())
    assert assessed["evaluated"] and len(assessed["assertions"]) == 7
