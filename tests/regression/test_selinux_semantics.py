"""PH0-DEF-001 regression: an empty /sys/fs/selinux directory is not evidence that SELinux is enabled.

The Python port must agree fact-for-fact with the corrected shell implementation in
docs/history/phase0/env_probe.sh (differential test over the same synthetic fixtures).
"""

from __future__ import annotations

import gzip
import shutil
import subprocess
from pathlib import Path

import pytest
from tests.conftest import REPO

from linuxforge.core.capabilities import selinux_report

pytestmark = pytest.mark.regression


def fixtures(t: Path) -> dict[str, tuple[Path, Path, Path, Path]]:
    (t / "kconfig_y").write_text("CONFIG_SECURITY_SELINUX=y\n")
    (t / "kconfig_n").write_text("# CONFIG_SECURITY_SELINUX is not set\nCONFIG_X=y\n")
    (t / "kconfig.gz").write_bytes(gzip.compress(b"CONFIG_A=y\nCONFIG_SECURITY_SELINUX=y\n"))
    (t / "mounts_none").write_text("none / ext4 rw 0 0\n")
    (t / "lsm_apparmor").write_text("lockdown,capability,landlock,yama,apparmor\n")
    (t / "lsm_selinux").write_text("lockdown,capability,selinux\n")
    cases: dict[str, tuple[Path, Path, Path, Path]] = {}
    (t / "c1/selinux").mkdir(parents=True)
    cases["c1_empty_dir_not_mounted"] = (t / "c1/selinux", t / "mounts_none", t / "kconfig_y", t / "absent_lsm")
    for name, enforce in (("c2", "1"), ("c3", "0")):
        (t / name / "selinux").mkdir(parents=True)
        (t / name / "selinux/enforce").write_text(enforce + "\n")
        (t / f"mounts_{name}").write_text(f"selinuxfs {t / name / 'selinux'} selinuxfs rw 0 0\n")
        cases[f"{name}_mounted_{enforce}"] = (
            t / name / "selinux",
            t / f"mounts_{name}",
            t / "kconfig_y",
            t / "lsm_selinux",
        )
    (t / "c4/selinux").mkdir(parents=True)
    (t / "c4/selinux/other").write_text("")
    (t / "mounts_c4").write_text(f"selinuxfs {t / 'c4/selinux'} selinuxfs rw 0 0\n")
    cases["c4_mode_unreadable"] = (t / "c4/selinux", t / "mounts_c4", t / "kconfig_y", t / "lsm_selinux")
    (t / "c5/selinux").mkdir(parents=True)
    (t / "c5/selinux/enforce").write_text("1\n")
    (t / "mounts_c5").write_text(f"tmpfs {t / 'c5/selinux'} tmpfs rw 0 0\n")
    cases["c5_wrong_fstype"] = (t / "c5/selinux", t / "mounts_c5", t / "kconfig_y", t / "lsm_apparmor")
    cases["c6_no_evidence"] = (t / "c6/none", t / "absent_mounts", t / "absent_kconfig", t / "absent_lsm")
    cases["c7_kernel_without_selinux"] = (t / "c7/none", t / "mounts_none", t / "kconfig_n", t / "lsm_apparmor")
    cases["c8_gzip_config"] = (t / "c1/selinux", t / "mounts_none", t / "kconfig.gz", t / "lsm_apparmor")
    return cases


def test_regression_empty_directory_is_disabled(tmp_path: Path) -> None:
    fs, mounts, kconfig, lsm = fixtures(tmp_path)["c1_empty_dir_not_mounted"]
    r = selinux_report(fs, mounts, kconfig, lsm)
    assert r == {
        "kernel_support": "yes",
        "lsm_active": "unknown",
        "fs_directory": "present-empty",
        "fs_mounted": "no",
        "status": "disabled",
        "mode": "not-applicable",
    }


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("c2_mounted_1", {"status": "enabled", "mode": "enforcing", "lsm_active": "yes"}),
        ("c3_mounted_0", {"status": "enabled", "mode": "permissive"}),
        ("c4_mode_unreadable", {"status": "enabled", "mode": "unknown"}),
        ("c5_wrong_fstype", {"fs_directory": "present-populated", "fs_mounted": "no", "status": "disabled"}),
        (
            "c6_no_evidence",
            {
                "kernel_support": "unknown",
                "fs_directory": "absent",
                "fs_mounted": "unknown",
                "status": "unknown",
                "mode": "unknown",
            },
        ),
        ("c7_kernel_without_selinux", {"kernel_support": "no", "lsm_active": "no"}),
        ("c8_gzip_config", {"kernel_support": "yes"}),
    ],
)
def test_cases(tmp_path: Path, case: str, expected: dict[str, str]) -> None:
    r = selinux_report(*fixtures(tmp_path)[case])
    assert {k: r[k] for k in expected} == expected


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash not available")
def test_python_port_matches_shell_implementation(tmp_path: Path) -> None:
    probe = REPO / "docs/history/phase0/env_probe.sh"
    for case, (fs, mounts, kconfig, lsm) in fixtures(tmp_path).items():
        script = (
            f'source "{probe}"; PROBE_SELINUXFS="{fs}" PROBE_MOUNTS="{mounts}" '
            f'PROBE_KCONFIG="{kconfig}" PROBE_LSM="{lsm}" selinux_report'
        )
        res = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=20, check=True)
        shell = {}
        for line in res.stdout.splitlines():
            if line.startswith("selinux_") and ": " in line:
                k, v = line.split(": ", 1)
                shell[k.removeprefix("selinux_")] = v.strip()
        py = selinux_report(fs, mounts, kconfig, lsm)
        assert {k: shell.get(k) for k in py} == py, case
