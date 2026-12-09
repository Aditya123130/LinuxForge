"""Owned-workspace refusals and edge paths (SAFE-01, SAFE-07, CORE-012): every refusal is a
SafetyViolation (or a reported leftover), never a silent action outside the run's own entries."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

import linuxforge.core.workspace as wsmod
from linuxforge.core.errors import SafetyViolation
from linuxforge.core.workspace import MARKER, Workspace, find_stale_workspaces, remove_stale_workspace, split_rel

pytestmark = pytest.mark.unit


@pytest.fixture
def ws(tmp_path: Path) -> Iterator[Workspace]:
    w = Workspace.create(tmp_path, "20261209T000000Z-0000abcd")
    yield w
    if w._fd is not None:
        w.teardown()


@pytest.mark.parametrize("path", ["a/b/c/d/e", f"{MARKER}/x", MARKER])
def test_split_rel_refuses_depth_and_the_marker(path: str) -> None:
    with pytest.raises(SafetyViolation):
        split_rel(path)


def test_closed_workspace_refuses_every_use(ws: Workspace) -> None:
    assert ws.teardown() == []
    with pytest.raises(SafetyViolation, match="closed"):
        _ = ws.fd
    assert ws.teardown() == []  # idempotent


def test_entry_limit(ws: Workspace, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wsmod, "MAX_ENTRIES", 2)
    ws.write_file("a", b"")
    ws.write_file("b", b"")
    with pytest.raises(SafetyViolation, match="entry limit"):
        ws.mkdir("c")


def test_creation_refusals(ws: Workspace) -> None:
    ws.write_file("f", b"x")
    with pytest.raises(SafetyViolation, match="already exists"):
        ws.write_file("f", b"y")
    with pytest.raises(SafetyViolation, match="parent of 'f/g' is not a directory"):
        ws.write_file("f/g", b"y")
    with pytest.raises(SafetyViolation, match="larger than 1 MiB"):
        ws.write_file("big", b"x" * (wsmod.MAX_FILE_BYTES + 1))
    with pytest.raises(SafetyViolation, match="not owned by this run"):
        ws.read_bytes("nope")


def test_hardlink_only_to_regular_files_and_rename_into_itself(ws: Workspace) -> None:
    ws.mkdir("d")
    with pytest.raises(SafetyViolation, match="hard links are only created to regular files"):
        ws.hardlink("d", "h")
    ws.mkdir("d/sub")
    with pytest.raises(SafetyViolation, match="cannot move a directory into itself"):
        ws.rename("d", "d/sub/d2")


def test_rename_never_overwrites_a_foreign_file(ws: Workspace) -> None:
    ws.write_file("a", b"1")
    (ws.root / "planted").write_bytes(b"foreign")
    with pytest.raises(SafetyViolation, match="not created by this run; not overwritten"):
        ws.rename("a", "planted")
    assert (ws.root / "planted").read_bytes() == b"foreign"
    os.unlink(ws.root / "planted")


def test_link_following_rules(ws: Workspace) -> None:
    ws.mkdir("d")
    ws.write_file("d/t", b"data")
    ws.symlink("t", "d/ok")
    assert ws.read_bytes("d/ok", follow=True) == b"data"
    ws.symlink("ghost", "d/dangling")
    with pytest.raises(FileNotFoundError):
        ws.read_bytes("d/dangling", follow=True)
    (ws.root / "d" / "foreign").write_bytes(b"x")
    ws.symlink("foreign", "d/to_foreign")
    with pytest.raises(SafetyViolation, match="which this run did not create"):
        ws.read_bytes("d/to_foreign", follow=True)
    os.unlink(ws.root / "d" / "foreign")
    os.symlink("../../outside", ws.root / "d" / "esc")  # planted: not via the API
    ws.adopt("d")
    assert ws.resolve_link("d/esc") is None
    with pytest.raises(SafetyViolation, match="points outside its directory"):
        ws.read_bytes("d/esc", follow=True)


def test_read_size_limit_and_append_refusals(ws: Workspace) -> None:
    ws.write_file("f", b"0123456789")
    with pytest.raises(SafetyViolation, match="larger than 4 bytes"):
        ws.read_bytes("f", limit=4)
    ws.mkdir("d")
    with pytest.raises(SafetyViolation, match="not a regular file of this run"):
        ws.append("d", b"x")
    with pytest.raises(SafetyViolation, match="not a regular file of this run"):
        ws.replace_content("d", b"x")
    with pytest.raises(SafetyViolation, match="larger than 1 MiB"):
        ws.replace_content("f", b"x" * (wsmod.MAX_FILE_BYTES + 1))
    ws.write_file("g", b"x" * (wsmod.MAX_FILE_BYTES - 1))
    with pytest.raises(SafetyViolation, match="larger than 1 MiB"):
        ws.append("g", b"yy")


def test_walk_skips_entries_removed_behind_the_ledger(ws: Workspace) -> None:
    ws.write_file("a", b"")
    ws.write_file("b", b"")
    os.unlink(ws.root / "a")
    assert ws.walk() == ["b"]


def test_adopt_rules(ws: Workspace) -> None:
    ws.write_file("f", b"")
    with pytest.raises(SafetyViolation, match="not a directory of this run"):
        ws.adopt("f")
    ws.mkdir("d")
    ws.write_file("d/known", b"")
    os.mkdir(ws.root / "d" / "new")
    (ws.root / "d" / "new" / "x").write_bytes(b"")
    assert ws.adopt("d") == ["d/new", "d/new/x"]
    os.mkfifo(ws.root / "d" / "pipe")
    with pytest.raises(SafetyViolation, match="special file; not adopted"):
        ws.adopt("d")
    os.unlink(ws.root / "d" / "pipe")


def test_chmod_refuses_symlinks_and_chgrp_refuses_foreign_groups(ws: Workspace) -> None:
    ws.write_file("t", b"")
    ws.symlink("t", "l")
    with pytest.raises(SafetyViolation, match="not a regular file or directory"):
        ws.chmod("l", 0o600)
    foreign = max({os.getegid(), *os.getgroups()}) + 12345
    with pytest.raises(SafetyViolation, match="not one of this process's groups"):
        ws.chgrp("t", foreign)
    ws.chgrp("t", os.getegid())


def test_remove_refusals_and_vanished_parent(ws: Workspace) -> None:
    with pytest.raises(SafetyViolation, match="not created by this run"):
        ws.remove("nope")
    ws.mkdir("d")
    ws.write_file("d/f", b"")
    with pytest.raises(SafetyViolation, match="still holds entries"):
        ws.remove("d")
    os.unlink(ws.root / "d" / "f")
    os.rmdir(ws.root / "d")
    ws.remove("d/f")  # parent already gone: nothing to delete, ledger updated
    ws.remove("d")
    assert ws.ledger == []


def test_teardown_reports_an_unremovable_root(ws: Workspace, monkeypatch: pytest.MonkeyPatch) -> None:
    def busy(_p: object) -> None:
        raise OSError(16, "Device or resource busy")

    monkeypatch.setattr(wsmod.os, "rmdir", busy)
    assert ws.teardown() == [f"{ws.root.name}: Device or resource busy"]


def test_stale_scan_ignores_symlinked_work_and_unreadable_entries(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    os.symlink(tmp_path / "real", tmp_path / "work")
    assert find_stale_workspaces(tmp_path) == []
    assert find_stale_workspaces(tmp_path / "absent") == []


def test_stale_scan_skips_directories_it_cannot_open(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    w = Workspace.create(tmp_path, "20261209T000000Z-0000beef")
    os.close(w.fd)
    w._fd = None
    real = os.open

    def refuse(path: object, flags: int, *a: object, **kw: object) -> int:
        if str(path).endswith("0000beef"):
            raise PermissionError(13, "Permission denied")
        return real(path, flags, *a, **kw)  # type: ignore[arg-type]

    monkeypatch.setattr(wsmod.os, "open", refuse)
    assert find_stale_workspaces(tmp_path) == []
    monkeypatch.undo()
    assert find_stale_workspaces(tmp_path) == [w.root]
    assert remove_stale_workspace(w.root) == []


def test_stale_purge_leaves_deep_directories_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    w = Workspace.create(tmp_path, "20261209T000000Z-0000cafe")
    os.close(w.fd)
    w._fd = None
    monkeypatch.setattr(wsmod, "MAX_DEPTH", 1)
    os.makedirs(w.root / "a" / "b")
    left = remove_stale_workspace(w.root)
    assert left and "a/b: not a regular file, symlink or directory" in left[0] and w.root.exists()
