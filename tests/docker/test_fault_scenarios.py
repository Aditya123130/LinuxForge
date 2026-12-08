"""Day 4 fault scenario in the run's own lab container (G4): FLT-10 stop -> detect -> start -> verify."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from linuxforge.backends.docker import DockerBackend
from linuxforge.core.capabilities import lab_image_check
from linuxforge.core.errors import LinuxForgeError
from linuxforge.core.executor import BoundedExecutor
from linuxforge.core.lifecycle import Runner
from linuxforge.core.status import Status
from linuxforge.evidence.verify import verify_bundle
from linuxforge.evidence.writer import new_run_id
from linuxforge.operations import default_registry

pytestmark = [pytest.mark.docker, pytest.mark.recovery]


@pytest.fixture(scope="module")
def lab_image() -> None:
    if os.environ.get("LINUXFORGE_SKIP_DOCKER"):
        pytest.skip("LINUXFORGE_SKIP_DOCKER set")
    ex = BoundedExecutor()
    try:
        DockerBackend(new_run_id(), ex).verify_rootless()
    except (LinuxForgeError, FileNotFoundError, OSError) as exc:
        pytest.skip(f"rootless Docker unavailable: {exc}")
    if lab_image_check(ex).state != "available":
        pytest.skip("lab image not built (make lab-image)")


@pytest.mark.timeout(300)
def test_flt10_container_stop_is_detected_recovered_and_removed(lab_image: None, tmp_path: Path) -> None:
    rec = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=tmp_path / "state").run("FLT-10")
    failed = [a.to_dict() for a in rec.assertions if a.outcome != "pass"]
    assert rec.status == Status.PASS, (rec.reason, failed)
    bundle = Path(rec.evidence_path or "")
    assert verify_bundle(bundle).ok
    stored = json.loads((bundle / "recovery.json").read_text())
    assert stored["detected"] and stored["recovered"] and stored["cleanup"]["verified"] is True
    assert set(stored["timings_seconds"]) == {"confirmation", "detection", "restoration", "cleanup"}
    assert all(v >= 0 for v in stored["timings_seconds"].values())
    assert DockerBackend(rec.run_id).list_owned(rec.run_id) == []
