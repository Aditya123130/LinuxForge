"""Source distributions must not capture mutable qualification records."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
from tests.conftest import REPO

pytestmark = pytest.mark.regression


@pytest.fixture
def package_source(tmp_path: Path) -> Path:
    source = tmp_path / "source"
    source.mkdir()
    for name in ("src", "experiments", "laboratories", "tests"):
        shutil.copytree(REPO / name, source / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(REPO / "scripts/bash_lab", source / "scripts/bash_lab")
    for name in (
        "pyproject.toml",
        "README.md",
        "SECURITY.md",
        "docs/limitations.md",
        "CHANGELOG.md",
        "LICENSE",
        "Makefile",
        "requirements.lock",
        ".gitignore",
    ):
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / name, source / name)
    record = source / "docs/history/pr1/README.md"
    record.parent.mkdir(parents=True)
    record.write_text("Qualification record: not a distribution input\n")
    for nested in ("docs/history/SECURITY.md", "docs/history/tests/notes.txt"):
        (source / nested).parent.mkdir(parents=True, exist_ok=True)
        (source / nested).write_text("Nested file with the name of a packaged one\n")
    return source


def build_sdist(source: Path, output: Path) -> Path:
    result = subprocess.run(
        [sys.executable, "-m", "build", "--sdist", "--outdir", str(output), str(source)],
        capture_output=True,
        text=True,
        timeout=45,
        env=os.environ | {"SOURCE_DATE_EPOCH": "1700000000"},
    )
    assert result.returncode == 0, result.stdout + result.stderr
    archives = list(output.glob("*.tar.gz"))
    assert len(archives) == 1
    return archives[0]


def archive_files(archive: Path) -> dict[str, bytes]:
    with tarfile.open(archive) as bundle:
        return {
            member.name.split("/", 1)[1]: extracted.read()
            for member in bundle.getmembers()
            if member.isfile() and (extracted := bundle.extractfile(member)) is not None
        }


def test_sdist_keeps_root_readme_and_runtime_assets_without_review_record(package_source: Path, tmp_path: Path) -> None:
    files = archive_files(build_sdist(package_source, tmp_path / "dist"))
    assert files["README.md"] == (package_source / "README.md").read_bytes()
    assert files["src/linuxforge/cli.py"] == (package_source / "src/linuxforge/cli.py").read_bytes()
    assert files["laboratories/compose.yaml"] == (package_source / "laboratories/compose.yaml").read_bytes()
    assert any(name.endswith("EXP-001.yaml") for name in files)
    assert any(name.startswith("scripts/bash_lab/") and name.endswith(".sh") for name in files)
    assert [name for name in files if name.startswith("docs/")] == ["docs/limitations.md"]


def test_sdist_hash_changes_for_packaged_readme_but_not_review_record(package_source: Path, tmp_path: Path) -> None:
    baseline = build_sdist(package_source, tmp_path / "baseline")
    original_hash = hashlib.sha256(baseline.read_bytes()).hexdigest()
    (package_source / "docs/history/pr1/README.md").write_text("Updated results and artifact hashes\n")
    records_changed = build_sdist(package_source, tmp_path / "records-changed")
    assert hashlib.sha256(records_changed.read_bytes()).hexdigest() == original_hash
    root_readme = package_source / "README.md"
    root_readme.write_text(root_readme.read_text() + "\nUpdated installation guidance.\n")
    readme_changed = build_sdist(package_source, tmp_path / "readme-changed")
    assert hashlib.sha256(readme_changed.read_bytes()).hexdigest() != original_hash
    assert archive_files(readme_changed)["README.md"] == root_readme.read_bytes()
