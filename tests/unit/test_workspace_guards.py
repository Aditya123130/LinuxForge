"""Owned workspace, safety guards and redaction (SAFE-01/04/09/11, NEG-03/04/06/08/10)."""

from __future__ import annotations

import contextlib
import os
import signal
from collections.abc import Iterator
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


@pytest.mark.regression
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


# ---------------------------------------------------------------- hardening campaign (2026-12-08): adversarial


@contextlib.contextmanager
def _must_not_block(seconds: int = 3) -> Iterator[None]:
    """Turns a hang (the defect) into a test failure instead of a stuck test run."""

    def fire(*_: object) -> None:
        raise TimeoutError(f"blocked for more than {seconds}s")

    old = signal.signal(signal.SIGALRM, fire)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


@pytest.mark.regression
def test_h_def_append_refuses_a_swapped_in_fifo_without_blocking(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("f.txt", b"x")
    os.unlink(ws.root / "f.txt")
    os.mkfifo(ws.root / "f.txt")  # another same-user process swaps the file for a FIFO
    with _must_not_block(), pytest.raises(OSError):
        ws.append("f.txt", b"y")
    os.unlink(ws.root / "f.txt")
    ws.ledger.remove("f.txt")
    assert ws.teardown() == []


@pytest.mark.regression
def test_h_def_replace_and_read_refuse_fifo_without_blocking(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("f.txt", b"x")
    os.unlink(ws.root / "f.txt")
    os.mkfifo(ws.root / "f.txt")
    with _must_not_block():
        with pytest.raises(OSError):
            ws.replace_content("f.txt", b"y")
        with pytest.raises(SafetyViolation, match="not a regular file"):
            ws.read_bytes("f.txt")
    assert ws.teardown() == []  # the FIFO sits at an owned name: unlinked like any entry


@pytest.mark.regression
def test_h_def_teardown_restores_an_owned_directory_left_read_only(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.mkdir("d")
    ws.write_file("d/f", b"x")
    ws.chmod("d", 0o000)
    assert ws.teardown() == [] and not ws.root.exists()


@pytest.mark.regression
def test_h_def_teardown_leftovers_never_call_own_entries_foreign(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    ws.write_file("keep.txt", b"x")
    ws.ledger.append("ghost/child")  # an entry that cannot be removed (its parent does not exist as a dir)
    ws.kinds["ghost/child"] = "file"
    (ws.root / "ghost").write_text("not a dir")  # makes removal of ghost/child fail with ENOTDIR
    left = ws.teardown()
    assert left and all("not created by LinuxForge" not in x for x in left)
    os.unlink(ws.root / "ghost")


@pytest.mark.regression
def test_h_def_stale_cleanup_handles_a_mode_0000_directory(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    (ws.root / "d").mkdir()
    (ws.root / "d" / "f").write_text("x")
    os.chmod(ws.root / "d", 0)
    os.close(ws.fd)  # simulate a run killed by SIGKILL: no in-memory ledger left
    assert find_stale_workspaces(tmp_path) == [ws.root]
    assert remove_stale_workspace(ws.root) == [] and not ws.root.exists()


@pytest.mark.regression
def test_h_def_stale_cleanup_never_blocks_on_or_trusts_a_fifo_or_huge_marker(tmp_path: Path) -> None:
    work = tmp_path / "work"
    fifo_dir = work / "20261208T000000Z-0000ffff"
    big_dir = work / "20261208T000000Z-0000eeee"
    fifo_dir.mkdir(parents=True)
    big_dir.mkdir()
    os.mkfifo(fifo_dir / MARKER)
    (big_dir / MARKER).write_text(big_dir.name + "\n" + "x" * 10_000)
    with _must_not_block():
        assert find_stale_workspaces(tmp_path) == []
        assert "left in place" in remove_stale_workspace(fifo_dir)[0]
        assert "left in place" in remove_stale_workspace(big_dir)[0]
    assert fifo_dir.exists() and big_dir.exists()


def test_stale_cleanup_leaves_special_files_and_reports_them(tmp_path: Path) -> None:
    ws = Workspace.create(tmp_path, RID)
    os.mkfifo(ws.root / "pipe")
    os.close(ws.fd)
    left = remove_stale_workspace(ws.root)
    assert left and "pipe" in left[0] and (ws.root / "pipe").exists()


@pytest.mark.regression
def test_hrd_012_host_global_ipv6_addresses_are_redacted_in_both_spellings(tmp_path: Path) -> None:
    from linuxforge.safety.guards import _host_ipv6_addresses

    table = tmp_path / "if_inet6"
    table.write_text(
        "20010db8000000000000000000000042 02 40 00 80 eth0\n"  # global (documentation prefix)
        "00000000000000000000000000000001 01 80 10 80 lo\n"  # loopback: kept
        "garbage line\n"
    )
    addrs = _host_ipv6_addresses(table)
    assert set(addrs) == {"2001:db8::42", "2001:0db8:0000:0000:0000:0000:0000:0042"}
    r = Redactor(hostname="h0", username="u0", home="/nonexistent", ipv4=[], ipv6=addrs)
    out = r("from 2001:db8::42 and 2001:0DB8:0000:0000:0000:0000:0000:0042, not 2001:db8::421 nor ::1")
    assert out == "from <host-ipv6> and <host-ipv6>, not 2001:db8::421 nor ::1"
    assert _host_ipv6_addresses(tmp_path / "absent") == []


@pytest.mark.regression
def test_hrd_013_writer_refuses_caller_supplied_reserved_manifest_keys(tmp_path: Path) -> None:
    from linuxforge.core.errors import EvidenceError
    from linuxforge.evidence.writer import REQUIRED_FILES, write_bundle

    files = {n: b"{}" for n in REQUIRED_FILES if n != "manifest.json"}
    for key in ("files", "run_id", "missing", "integrity"):
        with pytest.raises(EvidenceError, match="written by the writer"):
            write_bundle(tmp_path, RID, files, {key: []})
    assert not any(tmp_path.iterdir())


def test_writer_discards_a_partial_bundle_when_writing_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import linuxforge.evidence.writer as writer

    files = {n: b"{}" for n in writer.REQUIRED_FILES if n != "manifest.json"}
    calls = {"n": 0}
    real_fsync = os.fsync

    def failing_fsync(fd: int) -> None:
        calls["n"] += 1
        if calls["n"] == 3:
            raise OSError(28, "No space left on device")
        real_fsync(fd)

    monkeypatch.setattr(writer.os, "fsync", failing_fsync)
    with pytest.raises(OSError, match="No space"):
        writer.write_bundle(tmp_path, RID, files, {})
    assert list(tmp_path.iterdir()) == []  # neither the bundle nor its .partial directory remains
