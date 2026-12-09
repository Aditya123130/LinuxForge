"""ws_tar_create / ws_tar_extract (SCR-20/21 counterparts in Python, SAFE-01/02): archives of owned
entries round-trip, and a hostile archive in the workspace is refused before anything is extracted."""

from __future__ import annotations

import io
import tarfile
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import make_ctx

from linuxforge.core.context import OpContext
from linuxforge.core.errors import OperationError, SafetyViolation
from linuxforge.operations import default_registry

pytestmark = pytest.mark.integration


def op(name: str, ctx: OpContext, **args: Any) -> dict[str, Any]:
    spec = default_registry().get(name)
    return spec.check_output(spec.handler(ctx, spec.validate_params(args, "test")))


@pytest.fixture
def ctx(tmp_path: Path) -> Any:
    c = make_ctx(tmp_path)
    yield c
    if c.workspace is not None:
        c.workspace.teardown()


@pytest.mark.regression
def test_archive_round_trip(ctx: OpContext) -> None:
    ws = ctx.ensure_workspace()
    ws.mkdir("data")
    ws.write_file("data/a.txt", b"alpha\n")
    ws.write_file("data/b.txt", b"beta\n")
    made = op("ws_tar_create", ctx, archive="backup.tar", members=["data", "data/a.txt", "data/b.txt"])
    assert made["members"] == ["data/", "data/a.txt", "data/b.txt"] and made["size"] > 0
    out = op("ws_tar_extract", ctx, archive="backup.tar", into="restored")
    assert out["restored"] == ["data", "data/a.txt", "data/b.txt"] and out["count"] == 3
    assert ws.read_bytes("restored/data/b.txt") == b"beta\n"


def test_create_refuses_members_this_run_did_not_create(ctx: OpContext) -> None:
    ctx.ensure_workspace()
    with pytest.raises(SafetyViolation, match="not owned by this run"):
        op("ws_tar_create", ctx, archive="x.tar", members=["elsewhere"])


def _plant(ctx: OpContext, members: list[tarfile.TarInfo]) -> None:
    """Write a hand-made archive into an owned directory and adopt it (as a packaged tool's output)."""
    ws = ctx.ensure_workspace()
    ws.mkdir("in")
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for m in members:
            tf.addfile(m, io.BytesIO(b"x" * m.size) if m.isfile() else None)
    (ws.root / "in" / "evil.tar").write_bytes(buf.getvalue())
    ws.adopt("in")


def _member(name: str, kind: bytes = tarfile.REGTYPE, link: str = "") -> tarfile.TarInfo:
    ti = tarfile.TarInfo(name)
    ti.type, ti.linkname, ti.size = kind, link, 1 if kind == tarfile.REGTYPE else 0
    return ti


@pytest.mark.parametrize(
    ("members", "error"),
    [
        ([_member("../escape")], SafetyViolation),
        ([_member("a b/../../escape")], SafetyViolation),
        ([_member("/etc/evil")], SafetyViolation),
        ([_member("link", tarfile.SYMTYPE, "/etc/passwd")], SafetyViolation),
        ([_member("ok"), _member("hard", tarfile.LNKTYPE, "ok")], SafetyViolation),
        ([_member("fifo", tarfile.FIFOTYPE)], SafetyViolation),
        ([_member("a/b/c/d/e/f")], SafetyViolation),
    ],
)
@pytest.mark.regression
def test_hostile_archives_are_refused_before_extraction(
    ctx: OpContext, members: list[tarfile.TarInfo], error: type[Exception]
) -> None:
    _plant(ctx, members)
    with pytest.raises(error):
        op("ws_tar_extract", ctx, archive="in/evil.tar", into="out")
    assert not (ctx.ensure_workspace().root / "out").exists()  # nothing was extracted
    assert not (ctx.ensure_workspace().root.parent / "escape").exists()


def test_corrupt_archive_is_an_operation_error(ctx: OpContext) -> None:
    ws = ctx.ensure_workspace()
    ws.write_file("junk.tar", b"this is not a tar archive" * 10)
    with pytest.raises(OperationError, match="tar list failed"):
        op("ws_tar_extract", ctx, archive="junk.tar", into="out")
