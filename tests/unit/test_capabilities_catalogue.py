"""Capability evaluation and experiment catalogue discovery (CORE-003/005, EXP-*)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from tests.conftest import write_exp

from linuxforge.core import catalogue
from linuxforge.core.capabilities import KNOWN_CAPABILITIES, Check, check_capabilities, doctor
from linuxforge.core.errors import DefinitionError, UnknownExperimentError
from linuxforge.operations import default_registry

pytestmark = pytest.mark.unit


def probe() -> list[Check]:
    return [Check("linux", "supported", "available", ""), Check("kvm", "accessible", "unavailable", "no")]


def test_check_capabilities_maps_and_flags_unknown() -> None:
    res = {c.name: c.state for c in check_capabilities({"linux", "kvm", "selinux_enabled", "teleport"}, probe)}
    assert res == {"linux": "available", "kvm": "unavailable", "selinux_enabled": "unknown", "teleport": "unavailable"}


def test_every_operation_requirement_is_a_known_capability() -> None:
    for spec in default_registry():
        assert spec.requires <= set(KNOWN_CAPABILITIES), spec.name


@pytest.mark.integration
def test_doctor_is_read_only_and_never_claims_verified() -> None:
    checks = doctor(include_docker=False)
    names = {c.name for c in checks}
    assert {"linux", "os_release", "kernel", "architecture", "non_root", "selinux_enabled"} <= names
    assert all(c.kind != "verified" for c in checks)
    assert all(c.state in {"available", "unavailable", "limited", "unknown"} for c in checks)


def test_packaged_catalogue_contains_valid_day1_experiments() -> None:
    reg = default_registry()
    for exp_id in ("EXP-001", "EXP-002"):
        loaded = catalogue.load(exp_id, reg)
        assert loaded.experiment.id == exp_id and loaded.experiment.backend == "native"
        assert all(r.spec.side_effect == "read_only" for r in loaded.operations)


def test_entries_report_honest_states(catalogue_dir: Path) -> None:
    write_exp(
        catalogue_dir,
        "EXP-001",
        operations="  - id: osr\n    op: read_os_release",
        assertions="  - id: a\n    ref: osr.id\n    check: non_empty",
    )
    write_exp(catalogue_dir, "EXP-002", operations="  - id: x\n    op: shell")  # invalid: unknown op
    states = {e.id: e.state for e in catalogue.entries(default_registry(), catalogue_dir)}
    assert states["EXP-001"] == "implemented" and states["EXP-002"] == "invalid"
    assert states["EXP-003"] == "planned" and len(states) == 60


def test_out_of_plan_id_is_invalid(catalogue_dir: Path) -> None:
    write_exp(
        catalogue_dir,
        "EXP-099",
        operations="  - id: osr\n    op: read_os_release",
        assertions="  - id: a\n    ref: osr.id\n    check: non_empty",
    )
    e = [x for x in catalogue.entries(default_registry(), catalogue_dir) if x.id == "EXP-099"]
    assert e and e[0].state == "invalid"


def test_unknown_experiment(catalogue_dir: Path) -> None:
    with pytest.raises(UnknownExperimentError):
        catalogue.load("EXP-003", default_registry(), catalogue_dir)


def test_file_name_must_match_id(catalogue_dir: Path) -> None:
    p = write_exp(
        catalogue_dir,
        "EXP-001",
        operations="  - id: osr\n    op: read_os_release",
        assertions="  - id: a\n    ref: osr.id\n    check: non_empty",
    )
    p.rename(p.with_name("EXP-002.yaml"))
    with pytest.raises(DefinitionError, match="does not match"):
        catalogue.load("EXP-002", default_registry(), catalogue_dir)


def test_duplicate_ids_across_categories(catalogue_dir: Path) -> None:
    write_exp(catalogue_dir, "EXP-001", category="system")
    write_exp(catalogue_dir, "EXP-001", category="network")
    with pytest.raises(DefinitionError, match="duplicate"):
        catalogue.discover(catalogue_dir)


def test_symlinks_rejected(catalogue_dir: Path, tmp_path: Path) -> None:
    real = write_exp(tmp_path / "elsewhere", "EXP-001")
    (catalogue_dir / "system").mkdir()
    os.symlink(real, catalogue_dir / "system" / "EXP-001.yaml")
    with pytest.raises(DefinitionError, match="symlink"):
        catalogue.discover(catalogue_dir)
    os.unlink(catalogue_dir / "system" / "EXP-001.yaml")
    (catalogue_dir / "system").rmdir()
    os.symlink(real.parent, catalogue_dir / "system")
    with pytest.raises(DefinitionError, match="symlink"):
        catalogue.discover(catalogue_dir)


def test_env_override(catalogue_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LINUXFORGE_CATALOG", str(catalogue_dir))
    assert catalogue.catalogue_root() == catalogue_dir


def test_staleness_reasons() -> None:
    from pathlib import Path

    from linuxforge.evidence.index import VerifiedRun, staleness

    run = VerifiedRun("EXP-001", "r", Path("."), "a" * 64, "1.0.0", None)
    assert staleness(run, "a" * 64, "1.0.0") == []
    assert staleness(run, "b" * 64, "1.0.0") == ["definition changed since this run"]
    assert staleness(run, None, "1.0.0") == ["experiment is no longer in the catalogue or is invalid"]
    assert staleness(run, "a" * 64, "1.0.1") == ["recorded by linuxforge 1.0.0, current 1.0.1"]
    legacy = VerifiedRun("EXP-001", "r", Path("."))
    assert "bundle records no definition checksum" in staleness(legacy, "a" * 64, "1.0.0")
