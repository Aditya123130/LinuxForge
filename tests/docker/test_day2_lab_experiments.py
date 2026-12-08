"""Day 2 class B experiments in the rootless lab container (G2). EXP-047 waits for a real cron tick."""

from __future__ import annotations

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

pytestmark = pytest.mark.docker


@pytest.fixture(scope="module")
def lab_ready() -> None:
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
@pytest.mark.parametrize("exp_id", ["EXP-011", "EXP-012", "EXP-013", "EXP-014", "EXP-047"])
def test_lab_experiment_passes_and_container_is_removed(lab_ready: None, tmp_path: Path, exp_id: str) -> None:
    rec = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=tmp_path / "state").run(exp_id)
    failed = [a.to_dict() for a in rec.assertions if a.outcome != "pass"]
    assert rec.status == Status.PASS, (rec.reason, failed)
    assert verify_bundle(Path(rec.evidence_path or "")).ok
    assert DockerBackend(rec.run_id).list_owned(rec.run_id) == []
