"""FIN-DEF-001: every evidence bundle tracked in git must verify in a clean clone.

The release bundles under docs/release/evidence list stdout.log and stderr.log in their SHA256SUMS, but a
global ``*.log`` ignore rule kept those two files out of git: the working tree verified, a fresh clone did
not (and neither did any archive made from git). This checks git's own view of the tree, not the disk.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest
from tests.conftest import REPO

pytestmark = pytest.mark.regression


def _tracked() -> set[str]:
    if shutil.which("git") is None or not (REPO / ".git").exists():
        pytest.skip("not a git checkout (e.g. an sdist): nothing tracked to compare")
    out = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z"], capture_output=True, check=True, timeout=30)
    return set(out.stdout.decode().split("\0")) - {""}


def test_every_file_listed_by_a_tracked_bundle_is_tracked() -> None:
    tracked = _tracked()
    sums = [p for p in tracked if p.endswith("/SHA256SUMS")]
    bundles = sorted({p.rsplit("/", 1)[0] for p in sums if "/evidence/" in p or p.startswith("docs/day5/benchmarks/")})
    assert bundles, "no tracked evidence bundle found"
    missing = []
    for b in bundles:
        for line in (REPO / b / "SHA256SUMS").read_text().splitlines():
            name = line.split("  ", 1)[1] if "  " in line else ""
            if name and f"{b}/{name}" not in tracked:
                missing.append(f"{b}/{name}")
    assert missing == [], f"listed in SHA256SUMS but not tracked in git: {missing}"
