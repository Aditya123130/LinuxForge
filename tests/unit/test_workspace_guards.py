"""Owned workspace, safety guards and redaction (SAFE-01/04/09/11, NEG-03/04/06/08/10)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from linuxforge.core.errors import SafetyViolation
from linuxforge.core.workspace import MARKER, Workspace, find_stale_workspaces, remove_stale_workspace
from linuxforge.safety.guards import Redactor, is_dangerous_target, validate_plain_name

pytestmark = [pytest.mark.unit, pytest.mark.security]
RID = "20261208T000000Z-0000abcd"


def test_workspace_lifecycle(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    assert (ws.root / MARKER).read_text().strip() == RID
    assert oct(ws.root.stat().st_mode & 0o777) == "0o700"
    ws.write_file("note.txt", b"hi")
    ws.chmod("note.txt", 0o640)
    assert oct(ws.stat_entry("note.txt").st_mode & 0o777) == "0o640"
    assert ws.teardown() == [] and not ws.root.exists()


@pytest.mark.parametrize("name", ["../escape", "a/b", "/etc/passwd", "..", ".", "", ".hidden", "x" * 65, "a\x00b"])
def test_traversal_names_rejected(tmp_path: Path, name: str) -> None:
    ws = Workspace.create(tmp_path, RID)
    with pytest.raises(SafetyViolation):
        ws.write_file(name, b"x")
    assert ws.teardown() == []


def test_marker_cannot_be_overwritten(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    with pytest.raises(SafetyViolation):
        ws.write_file(MARKER, b"x")
    ws.teardown()


def test_planted_symlink_is_never_followed(tmp_path: Path) -> None:
    outside = tmp_path / "outside.txt"
    outside.write_text("precious")
    ws = Workspace.create(tmp_path, RID)
    os.symlink(outside, ws.root / "link")
    with pytest.raises(OSError):
        ws.write_file("link", b"overwrite")  # O_EXCL|O_NOFOLLOW
    assert outside.read_text() == "precious"
    with pytest.raises(SafetyViolation, match="not created by this run"):
        ws.remove("link")
    leftovers = ws.teardown()
    assert any("link" in x for x in leftovers) and outside.exists() and ws.root.exists()


def test_existing_directory_is_never_adopted(tmp_path: Path) -> None:
    (tmp_path / "work" / RID).mkdir(parents=True)
    with pytest.raises(FileExistsError):
        Workspace.create(tmp_path, RID)


def test_only_ledger_entries_can_be_deleted(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    (ws.root / "foreign").write_text("x")
    with pytest.raises(SafetyViolation):
        ws.remove("foreign")
    assert ws.teardown() == ["foreign: not created by LinuxForge, left in place"]
    assert (ws.root / "foreign").exists()


def test_size_limit(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    with pytest.raises(SafetyViolation, match="1 MiB"):
        ws.write_file("big", b"x" * (1024 * 1024 + 1))
    ws.teardown()


def test_stale_workspace_discovery_and_removal(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("a", b"1")
    (tmp_path / "work" / "unmarked").mkdir()
    bad = tmp_path / "work" / "wrongmarker"
    bad.mkdir()
    (bad / MARKER).write_text("someone-else\n")
    os.symlink(ws.root, tmp_path / "work" / "symlinked")
    assert [p.name for p in find_stale_workspaces(tmp_path)] == [RID]
    assert remove_stale_workspace(ws.root) == [] and not ws.root.exists()
    assert (tmp_path / "work" / "unmarked").exists() and bad.exists()


def test_stale_removal_leaves_special_files(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    os.mkfifo(ws.root / "fifo")
    left = remove_stale_workspace(ws.root)
    assert left and "fifo" in left[0] and ws.root.exists()


def test_stale_removal_unlinks_symlinks_without_following(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("must survive")
    ws = Workspace.create(tmp_path, RID)
    sub = ws.root / "sub"
    sub.mkdir(mode=0o500)  # read-only directory left behind by an interrupted run
    os.symlink(outside, ws.root / "escape")
    os.symlink(outside / "keep.txt", ws.root / "escape_file")
    assert remove_stale_workspace(ws.root) == [] and not ws.root.exists()
    assert (outside / "keep.txt").read_text() == "must survive"


def test_nested_paths_links_and_teardown(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.mkdir("docs")
    ws.write_file("docs/a.txt", b"alpha\n")
    ws.hardlink("docs/a.txt", "hard.txt")
    ws.symlink("docs/a.txt", "soft.txt")
    assert ws.stat_entry("hard.txt").st_ino == ws.stat_entry("docs/a.txt").st_ino
    assert ws.stat_entry("docs/a.txt").st_nlink == 2
    assert ws.read_bytes("soft.txt", follow=True) == b"alpha\n"
    ws.copy("docs/a.txt", "docs/b.txt")
    ws.rename("docs", "archive")
    assert ws.walk() == ["archive", "archive/a.txt", "archive/b.txt", "hard.txt", "soft.txt"]
    assert ws.resolve_link("soft.txt") == "docs/a.txt"  # link is now dangling
    with pytest.raises(FileNotFoundError):
        ws.read_bytes("soft.txt", follow=True)
    assert ws.teardown() == [] and not ws.root.exists()


@pytest.mark.parametrize("target", ["../outside", "/etc/passwd", "a/../../b", ""])
def test_symlink_targets_must_stay_inside(tmp_path: Path, target: str) -> None:
    ws = Workspace.create(tmp_path, RID)
    with pytest.raises(SafetyViolation):
        ws.symlink(target, "link")
    assert ws.ledger == []


def test_planted_symlink_directory_is_never_traversed(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    ws = Workspace.create(tmp_path, RID)
    ws.mkdir("d")
    (ws.root / "d").rmdir()
    os.symlink(outside, ws.root / "d")  # swapped by a concurrent process after creation
    with pytest.raises(OSError):
        ws.write_file("d/x.txt", b"x")
    assert list(outside.iterdir()) == []


def test_rename_never_overwrites_foreign_file(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("a.txt", b"a")
    (ws.root / "b.txt").write_text("foreign")
    with pytest.raises(SafetyViolation, match="not overwritten"):
        ws.rename("a.txt", "b.txt")
    assert (ws.root / "b.txt").read_text() == "foreign"


def test_chgrp_only_to_own_groups_and_chown_away_is_refused(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("f.txt", b"x")
    ws.chgrp("f.txt", os.getegid())
    with pytest.raises(SafetyViolation):
        ws.chgrp("f.txt", 0 if 0 not in os.getgroups() else 65534)
    if os.geteuid() != 0:
        assert ws.try_chown("f.txt", 0) == 1  # EPERM: unprivileged users cannot give files away


@pytest.mark.parametrize(
    ("path", "danger"),
    [
        ("/dev/sda", True),
        ("/dev/sdb1", True),
        ("/dev/nvme0n1p2", True),
        ("/dev/mapper/root", True),
        ("/dev/md0", True),
        ("/dev/loop3", True),
        ("/dev/vda", True),
        ("/mnt/c", True),
        ("/mnt/c/Windows", True),
        ("/dev/../dev/sda", True),
        ("/dev/null", False),
        ("/tmp/x", False),
        ("/mnt/wsl", False),
    ],
)
def test_dangerous_targets(path: str, danger: bool) -> None:
    assert is_dangerous_target(path) is danger


def test_plain_name() -> None:
    assert validate_plain_name("EXP-001.yaml") == "EXP-001.yaml"
    for bad in ("a/b", "..", "-x", " "):
        with pytest.raises(SafetyViolation):
            validate_plain_name(bad)


def test_redactor() -> None:
    r = Redactor(
        hostname="LabHost", username="alice", home="/home/alice", ipv4=["192.168.1.7"], extra_secrets=["s3cr3t"]
    )
    text = "alice@labhost:/home/alice/x 192.168.1.7 192.168.1.70 fe80::1:2:3 aa:bb:cc:dd:ee:ff s3cr3t malice"
    out = r(text)
    assert out == ("<user>@<host>:<home>/x <host-ipv4> 192.168.1.70 fe80::<redacted> <mac> <redacted-secret> malice")


def test_chmod_can_restore_a_mode_0000_file(tmp_path: Path) -> None:
    """D1-DEF-003 regression: chmod must not need read permission on the file."""
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("f", b"x")
    ws.chmod("f", 0o000)
    ws.chmod("f", 0o600)
    assert oct(ws.stat_entry("f").st_mode & 0o777) == "0o600"
    assert ws.teardown() == []


def test_chmod_refuses_a_file_swapped_for_a_symlink(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.write_text("x")
    outside.chmod(0o644)
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("f", b"x")
    (ws.root / "f").unlink()
    os.symlink(outside, ws.root / "f")
    with pytest.raises(SafetyViolation, match="regular file"):
        ws.chmod("f", 0o777)
    assert oct(outside.stat().st_mode & 0o777) == "0o644"
    ws.teardown()


@pytest.mark.skipif(os.geteuid() == 0, reason="root bypasses permission checks")
def test_probe_access_follows_permission_bits(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("f", b"x")
    for mode, expected in ((0o600, (True, True)), (0o400, (True, False)), (0o200, (False, True)), (0, (False, False))):
        ws.chmod("f", mode)
        assert ws.probe_access("f") == expected, oct(mode)
    with pytest.raises(SafetyViolation):
        ws.probe_access("not-mine")
    assert ws.teardown() == []
