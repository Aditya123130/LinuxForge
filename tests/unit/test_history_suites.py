"""Run history (CORE-015) and suites (CORE-016): persistence, failure handling, suite semantics."""

from __future__ import annotations

import multiprocessing
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest
from tests.conftest import build_test_registry, write_exp

from linuxforge.core import suites as suites_mod
from linuxforge.core.errors import DefinitionError, UnknownExperimentError
from linuxforge.core.history import SCHEMA_VERSION, History, HistoryError
from linuxforge.core.lifecycle import Runner, RunRecord
from linuxforge.core.status import Status

pytestmark = [pytest.mark.unit]


def _rec(run_id: str, exp: str = "EXP-001", status: Status = Status.PASS) -> RunRecord:
    rec = RunRecord(run_id, exp, "name", "native", False, status=status, reason="r")
    rec.started_at = rec.finished_at = "2026-12-08T00:00:00.000Z"
    rec.cleanup = {"verified": True}
    rec.provenance = {"tool_version": "t", "git_commit": None, "git_dirty": None, "definition_sha256": "a" * 64}
    return rec


def test_record_and_query_roundtrip(tmp_path: Path) -> None:
    h = History(tmp_path / "h.sqlite3")
    h.record(_rec("20261208T000000Z-00000001"))
    h.record(_rec("20261208T000000Z-00000002", "EXP-002", Status.FAIL), suite="smoke", suite_run_id="s1")
    rows = h.query()
    assert [r["run_id"] for r in rows] == ["20261208T000000Z-00000002", "20261208T000000Z-00000001"]
    assert h.query(status="FAIL")[0]["suite"] == "smoke"
    assert h.query(experiment="EXP-001")[0]["cleanup_verified"] == 1
    assert (tmp_path / "h.sqlite3").stat().st_mode & 0o777 == 0o600


def test_ddl_status_list_matches_enum(tmp_path: Path) -> None:
    h = History(tmp_path / "h.sqlite3")
    for i, st in enumerate(Status):
        h.record(_rec(f"20261208T000000Z-0000000{i}", status=st))
    assert len(h.query(limit=50)) == len(Status)


def test_filters_are_parameterised(tmp_path: Path) -> None:
    h = History(tmp_path / "h.sqlite3")
    h.record(_rec("20261208T000000Z-00000001"))
    assert h.query(experiment="EXP-001' OR '1'='1") == []
    assert len(h.query()) == 1


def test_duplicate_run_id_is_rejected_atomically(tmp_path: Path) -> None:
    h = History(tmp_path / "h.sqlite3")
    h.record(_rec("20261208T000000Z-00000001"))
    with pytest.raises(HistoryError, match="not recorded"):
        h.record(_rec("20261208T000000Z-00000001"))
    assert len(h.query()) == 1


def test_dry_runs_are_not_recorded(tmp_path: Path) -> None:
    rec = _rec("20261208T000000Z-00000001")
    rec.dry_run = True
    with pytest.raises(HistoryError, match="dry runs"):
        History(tmp_path / "h.sqlite3").record(rec)


def test_newer_schema_is_refused_and_untouched(tmp_path: Path) -> None:
    db = tmp_path / "h.sqlite3"
    History(db).record(_rec("20261208T000000Z-00000001"))
    with closing(sqlite3.connect(db)) as c, c:  # closing() closes; the inner `with c` commits
        c.execute("UPDATE meta SET value = ? WHERE key = 'schema_version'", (str(SCHEMA_VERSION + 1),))
    before = db.read_bytes()
    with pytest.raises(HistoryError, match="newer"):
        History(db).query()
    assert db.read_bytes() == before


def _foreign_db(path: Path) -> None:
    with closing(sqlite3.connect(path)) as c, c:
        c.execute("CREATE TABLE other (x)")


@pytest.mark.parametrize(
    ("prepare", "match"),
    [
        (lambda p: p.write_bytes(b"this is not a database" * 100), "unusable"),
        (_foreign_db, "did not create"),
    ],
)
def test_foreign_or_corrupt_files_are_not_replaced(
    tmp_path: Path, prepare: Callable[[Path], object], match: str
) -> None:
    db = tmp_path / "h.sqlite3"
    prepare(db)
    before = db.read_bytes()
    with pytest.raises(HistoryError, match=match):
        History(db).record(_rec("20261208T000000Z-00000001"))
    assert db.read_bytes() == before


def test_symlinked_database_refused(tmp_path: Path) -> None:
    target = tmp_path / "elsewhere.sqlite3"
    (tmp_path / "h.sqlite3").symlink_to(target)
    with pytest.raises(HistoryError, match="symlink"):
        History(tmp_path / "h.sqlite3").record(_rec("20261208T000000Z-00000001"))
    assert not target.exists()


def test_query_limits(tmp_path: Path) -> None:
    with pytest.raises(HistoryError):
        History(tmp_path / "h.sqlite3").query(limit=0)
    with pytest.raises(HistoryError):
        History(tmp_path / "h.sqlite3").query(status="GREAT")
    assert History(tmp_path / "missing.sqlite3").query() == []


def _writer(db: str, worker: int) -> None:
    h = History(Path(db))
    for i in range(10):
        h.record(_rec(f"20261208T000000Z-{worker:04x}{i:04x}"))


def test_concurrent_writers_lose_nothing(tmp_path: Path) -> None:
    db = tmp_path / "h.sqlite3"
    ctx = multiprocessing.get_context("spawn")
    procs = [ctx.Process(target=_writer, args=(str(db), w)) for w in range(4)]
    for p in procs:
        p.start()
    for p in procs:
        p.join(60)
        assert p.exitcode == 0
    assert len(History(db).query(limit=100)) == 40


# ---------------------------------------------------------------------------- suites
SUITES = """schema_version: 1
suites:
  mixed:
    description: one passing and one failing member
    experiments: [EXP-001, EXP-002]
"""


def test_suite_runs_every_member_and_reports_failures(catalogue_dir: Path, make_runner: Callable[..., Runner]) -> None:
    write_exp(catalogue_dir, "EXP-001")
    write_exp(catalogue_dir, "EXP-002", assertions="  - id: a1\n    ref: c.number\n    check: equals\n    expected: 7")
    (catalogue_dir / "suites.yaml").write_text(SUITES)
    reg = build_test_registry()
    label, ids = suites_mod.resolve(reg, suite="mixed", all_=False, root=catalogue_dir)
    recorded: list[str] = []
    res = suites_mod.run_suite(make_runner(reg), label, ids, on_record=lambda r, s, sid: recorded.append(sid))
    assert [m["status"] for m in res.members] == ["PASS", "FAIL"]
    assert res.status == Status.FAIL and res.counts() == {"PASS": 1, "FAIL": 1}
    assert recorded == [res.suite_run_id, res.suite_run_id] and res.residue == []


def test_all_selects_every_implemented_definition(catalogue_dir: Path) -> None:
    write_exp(catalogue_dir, "EXP-002")
    write_exp(catalogue_dir, "EXP-001")
    assert suites_mod.resolve(build_test_registry(), suite=None, all_=True, root=catalogue_dir) == (
        "all",
        ["EXP-001", "EXP-002"],
    )


def test_invalid_member_aborts_before_anything_runs(catalogue_dir: Path) -> None:
    write_exp(catalogue_dir, "EXP-001")
    write_exp(catalogue_dir, "EXP-002", operations="  - id: c\n    op: no_such_op")
    (catalogue_dir / "suites.yaml").write_text(SUITES)
    with pytest.raises(DefinitionError, match="EXP-002"):
        suites_mod.resolve(build_test_registry(), suite="mixed", all_=False, root=catalogue_dir)
    with pytest.raises(DefinitionError, match="EXP-002"):
        suites_mod.resolve(build_test_registry(), suite=None, all_=True, root=catalogue_dir)


@pytest.mark.parametrize(
    "text",
    [
        "schema_version: 1\nsuites:\n  x:\n    description: dup member\n    experiments: [EXP-001, EXP-001]\n",
        "schema_version: 1\nsuites:\n  Bad Name:\n    description: bad name\n    experiments: [EXP-001]\n",
        "schema_version: 1\nsuites:\n  x:\n    description: extra key\n    experiments: [EXP-001]\n    shell: ls\n",
        "schema_version: 1\nsuites:\n  x:\n    description: bad id\n    experiments: ['../EXP-001']\n",
    ],
)
def test_malformed_suites_file_rejected(catalogue_dir: Path, text: str) -> None:
    (catalogue_dir / "suites.yaml").write_text(text)
    with pytest.raises(DefinitionError):
        suites_mod.load_suites(catalogue_dir)


def test_unknown_suite(catalogue_dir: Path) -> None:
    with pytest.raises(UnknownExperimentError, match="unknown suite"):
        suites_mod.resolve(build_test_registry(), suite="nope", all_=False, root=catalogue_dir)


def test_residue_makes_the_suite_fail(catalogue_dir: Path, make_runner: Callable[..., Runner]) -> None:
    write_exp(catalogue_dir, "EXP-001")
    reg = build_test_registry()
    res = suites_mod.run_suite(
        make_runner(reg), "x", ["EXP-001"], docker_residue=lambda ids: [f"container of run {ids[0]} still present"]
    )
    assert res.members[0]["status"] == "PASS" and res.status == Status.FAIL
