"""LF-REV-003 regression: renaming an owned entry must never replace a destination it did not create.

The old code checked the destination with ``os.stat`` and then called plain ``os.rename``. A file created
between the two was overwritten (external review LF-REV-003, reproduced). The rename is now one kernel
step, ``renameat2(..., RENAME_NOREPLACE)``, with no fallback to a replacing rename.

The race test creates the foreign destination at the last possible instant, immediately before the
mutating call (``os.rename`` in the old code, ``renameat2`` in the new), so it is deterministic.
"""

from __future__ import annotations

import ctypes
import errno
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from linuxforge.core import workspace as wsmod
from linuxforge.core.errors import SafetyViolation
from linuxforge.core.workspace import Workspace

pytestmark = [pytest.mark.regression, pytest.mark.security]


@pytest.fixture
def ws(tmp_path: Path) -> Iterator[Workspace]:
    w = Workspace.create(tmp_path, "20261209T000000Z-0000r003")
    yield w
    if w._fd is not None:
        w.teardown()


def _plant(dir_fd: int, name: str) -> None:
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=dir_fd)
    os.write(fd, b"FOREIGN")
    os.close(fd)


def test_destination_created_just_before_the_rename_is_never_replaced(
    ws: Workspace, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws.write_file("owned", b"from the run")
    real_rename = os.rename
    real_renameat2 = getattr(wsmod, "_RENAMEAT2", None)

    def racing_rename(src: Any, dst: Any, *, src_dir_fd: int | None = None, dst_dir_fd: int | None = None) -> None:
        if dst == "foreign" and dst_dir_fd is not None:
            _plant(dst_dir_fd, "foreign")
        real_rename(src, dst, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

    def racing_renameat2(sfd: int, src: bytes, dfd: int, dst: bytes, flags: int) -> int:
        if dst == b"foreign":
            _plant(dfd, "foreign")
        assert real_renameat2 is not None
        return real_renameat2(sfd, src, dfd, dst, flags)

    monkeypatch.setattr(wsmod.os, "rename", racing_rename)
    monkeypatch.setattr(wsmod, "_RENAMEAT2", racing_renameat2, raising=False)
    with pytest.raises(SafetyViolation, match="not created by this run; not overwritten"):
        ws.rename("owned", "foreign")
    monkeypatch.undo()
    assert (ws.root / "foreign").read_bytes() == b"FOREIGN"  # the foreign file is intact
    assert (ws.root / "owned").read_bytes() == b"from the run"  # the source did not move
    assert "owned" in ws.ledger and "foreign" not in ws.ledger  # the ledger did not change
    os.unlink(ws.root / "foreign")  # not ours: teardown would (rightly) refuse to remove it


def test_planted_dangling_symlink_at_the_destination_is_refused_not_followed(ws: Workspace, tmp_path: Path) -> None:
    ws.write_file("owned", b"x")
    outside = tmp_path / "outside-target"
    os.symlink(outside, ws.root / "link")
    with pytest.raises(SafetyViolation, match="not overwritten"):
        ws.rename("owned", "link")
    assert not outside.exists() and os.path.islink(ws.root / "link")
    os.unlink(ws.root / "link")


def test_successful_renames_keep_the_ledger_and_children(ws: Workspace) -> None:
    ws.mkdir("d")
    ws.write_file("d/f", b"1")
    ws.rename("d", "e")
    assert (ws.root / "e" / "f").read_bytes() == b"1" and not (ws.root / "d").exists()
    assert {"e", "e/f"} <= set(ws.ledger) and "d" not in ws.ledger and ws.kinds["e/f"] == "file"


def test_without_renameat2_the_rename_is_refused_not_degraded(ws: Workspace, monkeypatch: pytest.MonkeyPatch) -> None:
    ws.write_file("owned", b"x")
    monkeypatch.setattr(wsmod, "_RENAMEAT2", None)
    with pytest.raises(SafetyViolation, match="unavailable"):
        ws.rename("owned", "new")
    assert (ws.root / "owned").exists() and not (ws.root / "new").exists()


@pytest.mark.parametrize("err", [errno.EINVAL, errno.ENOSYS, errno.EOPNOTSUPP])
def test_filesystem_without_noreplace_support_is_refused(
    ws: Workspace, monkeypatch: pytest.MonkeyPatch, err: int
) -> None:
    ws.write_file("owned", b"x")

    def unsupported(*_: Any) -> int:
        ctypes.set_errno(err)
        return -1

    monkeypatch.setattr(wsmod, "_RENAMEAT2", unsupported)
    with pytest.raises(SafetyViolation, match="cannot rename without replacing"):
        ws.rename("owned", "new")
    assert (ws.root / "owned").exists()


def test_other_kernel_errors_propagate(ws: Workspace, monkeypatch: pytest.MonkeyPatch) -> None:
    ws.write_file("owned", b"x")

    def denied(*_: Any) -> int:
        ctypes.set_errno(errno.EACCES)
        return -1

    monkeypatch.setattr(wsmod, "_RENAMEAT2", denied)
    with pytest.raises(PermissionError):
        ws.rename("owned", "new")


def test_renameat2_is_available_on_the_release_platform() -> None:
    assert wsmod._RENAMEAT2 is not None  # glibc on the qualified Ubuntu host; elsewhere renames are refused
