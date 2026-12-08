"""Run history in SQLite (CORE-015, CLI-13; ADR-11).

* One row per executed (non-dry) run: identity, experiment, backend, status, timing, cleanup
  outcome, evidence reference and provenance. Raw output is never stored here; it stays in the
  evidence bundle the row points to.
* All SQL is parameterised; each write is one transaction; WAL mode plus a busy timeout lets
  concurrent LinuxForge processes append safely.
* A database with a newer schema, an unreadable file or a non-SQLite file is reported as a
  ``HistoryError`` and never silently replaced or "repaired". History failures never change the
  status of the run itself; callers report them separately.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from linuxforge.core.errors import LinuxForgeError
from linuxforge.core.status import Status
from linuxforge.core.workspace import default_state_dir
from linuxforge.evidence.writer import utc_now

if TYPE_CHECKING:
    from linuxforge.core.lifecycle import RunRecord

SCHEMA_VERSION = 1
MAX_QUERY_LIMIT = 1000
_STATUSES = tuple(s.value for s in Status)

_DDL = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs (
    run_id            TEXT PRIMARY KEY,
    experiment_id     TEXT NOT NULL,
    experiment_name   TEXT NOT NULL,
    backend           TEXT NOT NULL,
    status            TEXT NOT NULL CHECK (status IN ('PASS', 'FAIL', 'ERROR', 'TIMEOUT', 'BLOCKED', 'SKIP')),
    reason            TEXT NOT NULL,
    interrupted       INTEGER NOT NULL CHECK (interrupted IN (0, 1)),
    started_at        TEXT NOT NULL,
    finished_at       TEXT NOT NULL,
    duration_ms       REAL NOT NULL CHECK (duration_ms >= 0),
    assertions_total  INTEGER NOT NULL,
    assertions_passed INTEGER NOT NULL,
    cleanup_verified  INTEGER CHECK (cleanup_verified IN (0, 1)),
    evidence_path     TEXT,
    evidence_error    TEXT,
    tool_version      TEXT,
    git_commit        TEXT,
    git_dirty         INTEGER CHECK (git_dirty IN (0, 1)),
    definition_sha256 TEXT,
    suite             TEXT,
    suite_run_id      TEXT,
    recorded_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS runs_by_experiment ON runs (experiment_id, started_at);
CREATE INDEX IF NOT EXISTS runs_by_suite ON runs (suite_run_id);
INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', '1');
"""
_CREATE_SCRIPT = "BEGIN IMMEDIATE;\n" + _DDL + "COMMIT;\n"

COLUMNS = (
    "run_id", "experiment_id", "experiment_name", "backend", "status", "reason", "interrupted",
    "started_at", "finished_at", "duration_ms", "assertions_total", "assertions_passed",
    "cleanup_verified", "evidence_path", "evidence_error", "tool_version", "git_commit", "git_dirty",
    "definition_sha256", "suite", "suite_run_id", "recorded_at",
)  # fmt: skip


class HistoryError(LinuxForgeError):
    """The history database is unusable; the run result itself is unaffected."""


def default_history_path() -> Path:
    return default_state_dir() / "history.sqlite3"


def _bool(value: Any) -> int | None:
    return None if value is None else int(bool(value))


@dataclass
class History:
    path: Path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        if self.path.is_symlink():
            raise HistoryError(f"history database {self.path} is a symlink; refusing to use it")
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            conn = sqlite3.connect(self.path, timeout=5.0, isolation_level=None)
        except sqlite3.Error as exc:
            raise HistoryError(f"cannot open history database {self.path}: {exc}") from exc
        with closing(conn):
            try:
                conn.execute("PRAGMA busy_timeout = 5000")
                self._ensure_schema(conn)  # before WAL: a foreign database must not be modified at all
                conn.execute("PRAGMA journal_mode = WAL")
                yield conn
            except sqlite3.DatabaseError as exc:
                raise HistoryError(f"history database {self.path} is unusable: {exc}") from exc

    def _ensure_schema(self, conn: sqlite3.Connection) -> None:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        if "meta" in tables:
            row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
            version = int(row[0]) if row and str(row[0]).isdigit() else None
            if version is None:
                raise HistoryError(f"history database {self.path} has no valid schema_version")
            if version > SCHEMA_VERSION:
                raise HistoryError(
                    f"history database {self.path} has schema {version}, newer than this LinuxForge "
                    f"({SCHEMA_VERSION}); not modified"
                )
            if version < SCHEMA_VERSION:  # pragma: no cover - no older schema exists in 1.0
                raise HistoryError(f"history schema {version} needs migration; not modified")
            if "runs" not in tables:
                raise HistoryError(f"history database {self.path} is missing its runs table")
            return
        if tables:
            raise HistoryError(f"{self.path} is an SQLite database that LinuxForge did not create; not modified")
        # One script = one transaction; idempotent if two processes create the database at once.
        try:
            conn.executescript(_CREATE_SCRIPT)
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        self.path.chmod(0o600)

    def record(self, rec: RunRecord, *, suite: str | None = None, suite_run_id: str | None = None) -> None:
        if rec.dry_run:
            raise HistoryError("dry runs are not recorded in history (they execute nothing)")
        passed = sum(a.outcome == "pass" for a in rec.assertions)
        prov = rec.provenance or {}
        row = (
            rec.run_id, rec.experiment_id, rec.experiment_name, rec.backend, rec.status.value, rec.reason,
            int(rec.interrupted), rec.started_at, rec.finished_at, max(rec.duration_ms, 0.0),
            len(rec.assertions), passed, _bool(rec.cleanup.get("verified")), rec.evidence_path,
            rec.evidence_error, prov.get("tool_version"), prov.get("git_commit"), _bool(prov.get("git_dirty")),
            prov.get("definition_sha256"), suite, suite_run_id, utc_now(),
        )  # fmt: skip
        placeholders = ", ".join("?" for _ in COLUMNS)
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(f"INSERT INTO runs ({', '.join(COLUMNS)}) VALUES ({placeholders})", row)  # noqa: S608
                conn.execute("COMMIT")
            except sqlite3.IntegrityError as exc:
                conn.execute("ROLLBACK")
                raise HistoryError(f"run {rec.run_id} not recorded: {exc}") from exc
            except BaseException:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise

    def query(
        self,
        *,
        experiment: str | None = None,
        status: str | None = None,
        suite_run_id: str | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        if not (1 <= limit <= MAX_QUERY_LIMIT):
            raise HistoryError(f"limit must be between 1 and {MAX_QUERY_LIMIT}")
        if status is not None and status not in _STATUSES:
            raise HistoryError(f"unknown status {status!r}")
        clauses, params = [], []
        for column, value in (("experiment_id", experiment), ("status", status), ("suite_run_id", suite_run_id)):
            if value is not None:
                clauses.append(f"{column} = ?")
                params.append(value)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT {', '.join(COLUMNS)} FROM runs {where} ORDER BY started_at DESC, run_id DESC LIMIT ?"  # noqa: S608
        if not self.path.exists():
            return []
        with self._connect() as conn:
            rows = conn.execute(sql, (*params, limit)).fetchall()
        return [dict(zip(COLUMNS, r, strict=True)) for r in rows]
