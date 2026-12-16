"""Every link and repository path in the current documentation resolves (the history archive keeps its old paths)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from tests.conftest import REPO

pytestmark = pytest.mark.regression

LINK = re.compile(r"\]\(([^)\s]+)\)")
CODE_PATH = re.compile(r"`((?:docs|scripts|src|tests|experiments|laboratories|\.github)/[\w./-]+)`")
HEADING = re.compile(r"^#{1,6} +(.+?) *$", re.M)
FENCE = re.compile(r"^```.*?^```", re.M | re.S)


def _current() -> list[Path]:
    if not (REPO / "docs/README.md").is_file():
        pytest.skip("the documentation is not part of the source distribution")
    docs = [p for p in (REPO / "docs").rglob("*.md") if "history" not in p.relative_to(REPO / "docs").parts[:1]]
    return sorted([*REPO.glob("*.md"), *(REPO / ".github").rglob("*.md"), *docs, REPO / "docs/history/README.md"])


def _anchor(heading: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", heading).replace("`", "").lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def test_every_internal_link_resolves() -> None:
    broken = []
    for doc in _current():
        text = FENCE.sub("", doc.read_text(encoding="utf-8"))
        for target in LINK.findall(text):
            if re.match(r"[a-z]+:", target):
                continue
            path, _, fragment = target.partition("#")
            dest = (doc.parent / path).resolve() if path else doc
            if not dest.exists() or not dest.is_relative_to(REPO):
                broken.append(f"{doc.relative_to(REPO)}: {target}")
                continue
            headings = {_anchor(h) for h in HEADING.findall(dest.read_text(encoding="utf-8"))} if fragment else set()
            if fragment and fragment not in headings:
                broken.append(f"{doc.relative_to(REPO)}: {target} (no such heading)")
    assert broken == []


def test_repository_paths_named_in_current_documents_exist() -> None:
    missing = []
    for doc in _current():
        # The history index maps old paths to current ones; tracked evidence and captured records are never edited.
        if doc.relative_to(REPO).as_posix().startswith(("docs/history/", "docs/evidence/", "docs/release/final/")):
            continue
        for path in CODE_PATH.findall(doc.read_text(encoding="utf-8")):
            if not (REPO / path.rstrip(".")).exists():
                missing.append(f"{doc.relative_to(REPO)}: {path}")
    assert missing == []


def test_root_holds_only_conventional_files() -> None:
    _current()
    allowed = {"README.md", "CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md", "CODE_OF_CONDUCT.md", "CLAUDE.md"}
    assert {p.name for p in REPO.glob("*.md")} <= allowed
    assert not list(REPO.glob("*.csv"))
