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


@pytest.mark.parametrize("exp_id", ["EXP-001", "EXP-002", "EXP-009"])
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


def test_evidence_records_definition_and_source_revision(tmp_path: Path) -> None:
    import hashlib
    import subprocess

    from tests.conftest import REPO

    rec = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=tmp_path / "state").run("EXP-001")
    bundle = Path(rec.evidence_path or "")
    prov = json.loads((bundle / "result.json").read_text())["provenance"]
    manifest = json.loads((bundle / "manifest.json").read_text())
    assert manifest["provenance"] == prov
    assert prov["definition_sha256"] == hashlib.sha256((bundle / "experiment.yaml").read_bytes()).hexdigest()
    if (REPO / ".git").exists():
        head = subprocess.run(
            ["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10, check=True
        ).stdout.strip()
        assert prov["git_commit"] == head and isinstance(prov["git_dirty"], bool)
    else:
        assert prov["git_commit"] is None and prov["git_reason"]


def test_installed_package_records_no_commit(tmp_path: Path) -> None:
    from linuxforge.evidence.provenance import source_revision

    info = source_revision(root=tmp_path)
    assert info["git_commit"] is None and "installed package" in info["git_reason"]


def test_exp009_leaves_no_workspace_behind(tmp_path: Path) -> None:
    state = tmp_path / "state"
    rec = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=state).run("EXP-009")
    assert rec.status == Status.PASS
    assert rec.cleanup["steps"] == [{"id": "remove_probe", "op": "ws_remove", "outcome": "ok"}]
    assert rec.cleanup["workspace"] == {"created": True, "removed": True, "leftovers": []}
    assert list((state / "work").iterdir()) == []
