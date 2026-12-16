"""Experiment outcome statuses, their precedence and CLI exit codes (docs/architecture.md ADR-10, MDP p.4).

Meaning of each terminal status:

PASS     every mandatory assertion passed AND cleanup was verified complete.
FAIL     an assertion failed, or cleanup/recovery could not be verified (never PASS with leftovers).
ERROR    unexpected execution error, unreadable input at run time, evidence write failure, or
         operator interruption (SIGINT/SIGTERM; the record carries ``interrupted=true``).
TIMEOUT  the experiment or an operation exceeded its permitted duration.
BLOCKED  a capability or prerequisite is unavailable (detected before execution), or a safety
         precondition (e.g. running as root) is not met.
SKIP     intentionally not executed (dry run).

When several apply, the worst wins: ERROR > TIMEOUT > FAIL > BLOCKED > SKIP > PASS.
"""

from __future__ import annotations

from enum import StrEnum


class Status(StrEnum):
    PASS = "PASS"  # noqa: S105 - a status name, not a password
    FAIL = "FAIL"
    ERROR = "ERROR"
    TIMEOUT = "TIMEOUT"
    BLOCKED = "BLOCKED"
    SKIP = "SKIP"


_RANK = {
    Status.PASS: 0,
    Status.SKIP: 1,
    Status.BLOCKED: 2,
    Status.FAIL: 3,
    Status.TIMEOUT: 4,
    Status.ERROR: 5,
}


def worst(*statuses: Status) -> Status:
    """Return the highest-precedence status (ERROR > TIMEOUT > FAIL > BLOCKED > SKIP > PASS)."""
    if not statuses:
        raise ValueError("worst() needs at least one status")
    return max(statuses, key=_RANK.__getitem__)


class ExitCode:
    """Stable process exit codes (ADR-10)."""

    OK = 0
    FAIL = 1
    USAGE = 2  # bad arguments, unknown experiment, schema/validation error
    ERROR = 3
    TIMEOUT = 4
    BLOCKED = 5  # missing capability or unmet safety precondition
    SKIP = 6
    INTERRUPTED = 130


STATUS_EXIT = {
    Status.PASS: ExitCode.OK,
    Status.FAIL: ExitCode.FAIL,
    Status.ERROR: ExitCode.ERROR,
    Status.TIMEOUT: ExitCode.TIMEOUT,
    Status.BLOCKED: ExitCode.BLOCKED,
    Status.SKIP: ExitCode.OK,  # a requested dry run that completed is a success for the caller
}
