"""Bounded subprocess execution (CORE-007/008, SAFE-02, NEG-07, NEG-09). Uses harmless coreutils."""

from __future__ import annotations

import os
import time

import pytest

from linuxforge.core.errors import SafetyViolation
from linuxforge.core.executor import BoundedExecutor

pytestmark = pytest.mark.integration

TEST_PROGRAMS = frozenset({"uname", "sleep", "yes", "sh", "env", "true"})


def ex() -> BoundedExecutor:
    return BoundedExecutor(allowed_programs=TEST_PROGRAMS)


def test_default_allowlist_excludes_shells() -> None:
    for prog in ("sh", "bash", "python3", "rm", "kill", "sudo", "cat"):
        with pytest.raises(SafetyViolation, match="not allowlisted"):
            BoundedExecutor().resolve_program(prog)


@pytest.mark.parametrize("prog", ["/bin/sh", "../uname", "./uname"])
def test_paths_as_program_rejected(prog: str) -> None:
    with pytest.raises(SafetyViolation):
        ex().run([prog], timeout=1)


@pytest.mark.parametrize(
    ("argv", "timeout"),
    [([], 1), (["uname"], 0), (["uname"], -1), (["uname"], 301), (["uname", "a\x00b"], 1), (["uname"] * 65, 1)],
)
def test_invalid_requests_rejected(argv: list[str], timeout: float) -> None:
    with pytest.raises(SafetyViolation):
        ex().run(argv, timeout=timeout)


def test_disallowed_environment_rejected() -> None:
    with pytest.raises(SafetyViolation, match="environment"):
        ex().run(["true"], timeout=1, extra_env={"LD_PRELOAD": "/x.so"})


def test_successful_run_and_minimal_environment() -> None:
    r = ex().run(["env"], timeout=5)
    assert r.ok and r.returncode == 0
    keys = {line.split("=", 1)[0] for line in r.text().splitlines()}
    assert keys == {"PATH", "LC_ALL", "LANG"}


def test_timeout_kills_process_group_including_children() -> None:
    e = ex()
    seen: list[int] = []

    class Spy(set[int]):
        def add(self, v: int) -> None:
            seen.append(v)
            super().add(v)

    e.ledger.groups = Spy()
    start = time.monotonic()
    r = e.run(["sh", "-c", "sleep 30 & sleep 30; wait"], timeout=0.5)
    assert r.timed_out and not r.ok and time.monotonic() - start < 5
    assert len(seen) == 1 and e.ledger.groups == set()
    with pytest.raises(ProcessLookupError):  # no member of the group (parent or child) survives
        os.killpg(seen[0], 0)


def test_output_cap_stops_runaway_writer() -> None:
    r = ex().run(["yes"], timeout=10, output_cap=4096)
    assert r.output_limit_exceeded and r.stdout_truncated and len(r.stdout) == 4096 and not r.ok


def test_background_descendant_is_killed_without_waiting_for_timeout() -> None:
    e = ex()
    start = time.monotonic()
    r = e.run(["sh", "-c", "sleep 30 & echo started"], timeout=20)
    assert "started" in r.text() and r.returncode == 0 and not r.timed_out
    assert r.descendants_killed and time.monotonic() - start < 5
    assert e.ledger.groups == set()


def test_ledger_terminate_all_only_touches_registered_groups() -> None:
    e = ex()
    assert e.ledger.terminate_all(grace=0.1) == []
