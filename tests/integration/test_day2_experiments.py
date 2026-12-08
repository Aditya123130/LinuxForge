"""Day 2 class A experiments executed for real through the production registry (G2).

Class B (lab container) experiments are in tests/docker/test_day2_lab_experiments.py.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from linuxforge.core.lifecycle import Runner
from linuxforge.core.status import Status
from linuxforge.core.suites import load_suites
from linuxforge.evidence.verify import verify_bundle
from linuxforge.operations import default_registry

pytestmark = pytest.mark.integration

CLASS_A = [
    "EXP-003", "EXP-004", "EXP-005", "EXP-006", "EXP-007", "EXP-008", "EXP-010", "EXP-015", "EXP-016",
    "EXP-017", "EXP-018", "EXP-019", "EXP-020", "EXP-043", "EXP-044", "EXP-045", "EXP-046", "EXP-048",
    "EXP-058", "EXP-059", "EXP-060",
]  # fmt: skip


@pytest.mark.parametrize("exp_id", CLASS_A)
def test_class_a_experiment_passes_with_verified_evidence(tmp_path: Path, exp_id: str) -> None:
    rec = Runner(default_registry(), evidence_root=tmp_path / "ev", state_dir=tmp_path / "state").run(exp_id)
    failed = [a.to_dict() for a in rec.assertions if a.outcome != "pass"]
    assert rec.status == Status.PASS, (rec.reason, failed)
    rep = verify_bundle(Path(rec.evidence_path or ""))
    assert rep.ok and rep.status == "PASS"
    work = tmp_path / "state" / "work"
    assert not work.exists() or list(work.iterdir()) == [], "the run's workspace must be removed"


def test_day2_suite_lists_every_day2_experiment() -> None:
    suites = load_suites()
    lab = set(suites["lab"].experiments)
    assert set(suites["day2"].experiments) == set(CLASS_A) | lab
    assert lab == {"EXP-011", "EXP-012", "EXP-013", "EXP-014", "EXP-047"}
