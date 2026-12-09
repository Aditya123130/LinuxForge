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


@pytest.mark.regression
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


# ---------------------------------------------------------------- hardening campaign (2026-12-08): adversarial
def test_child_that_closes_its_pipes_and_hangs_is_still_bounded() -> None:
    """No EOF wait can be used to escape the deadline: the leader closes stdout/stderr, then sleeps."""
    start = time.monotonic()
    r = ex().run(["sh", "-c", "exec >&- 2>&-; sleep 30"], timeout=1)
    assert r.timed_out and not r.ok and time.monotonic() - start < 6


def test_stderr_flood_is_capped_like_stdout() -> None:
    r = ex().run(["sh", "-c", "yes 1>&2"], timeout=10, output_cap=2048)
    assert r.output_limit_exceeded and r.stderr_truncated and len(r.stderr) == 2048 and not r.stdout_truncated


@pytest.mark.regression
def test_terminate_all_escalates_to_sigkill_for_a_group_ignoring_sigterm() -> None:
    e = ex()
    proc = e.spawn(["sh", "-c", "trap '' TERM; sleep 30 & wait; sleep 30"])
    time.sleep(0.2)  # let the trap be installed
    start = time.monotonic()
    assert e.ledger.terminate_all(grace=0.3) == []
    assert time.monotonic() - start < 5 and e.ledger.groups == set()
    proc.wait(timeout=5)
    with pytest.raises(ProcessLookupError):
        os.killpg(proc.pid, 0)


@pytest.mark.regression
def test_stop_owned_escalates_and_reaps() -> None:
    e = ex()
    proc = e.spawn(["sh", "-c", "trap '' TERM; sleep 30"])
    time.sleep(0.2)
    rc = e.stop_owned(proc, grace=0.3)
    assert rc is not None and rc < 0 and e.ledger.groups == set()


@pytest.mark.regression
def test_eperm_on_a_reused_group_id_never_crashes_cleanup(monkeypatch: pytest.MonkeyPatch) -> None:
    """A recorded group that vanished and whose id now belongs to another user's process (EPERM) is not ours.

    Before the fix ``terminate_all`` treated EPERM as "alive" and then raised PermissionError from SIGKILL.
    """
    import linuxforge.core.executor as mod

    def killpg(pgid: int, sig: int) -> None:
        raise PermissionError(1, "Operation not permitted")

    monkeypatch.setattr(mod.os, "killpg", killpg)
    e = ex()
    e.ledger.groups.add(999_999)
    assert e.ledger.terminate_all(grace=0.1) == []
    assert e.ledger.groups == set()


def test_spawn_rejects_invalid_argv_and_unknown_programs() -> None:
    with pytest.raises(SafetyViolation):
        ex().spawn([])
    with pytest.raises(SafetyViolation):
        ex().spawn(["sleep", "1\x00"])
    with pytest.raises(SafetyViolation, match="not allowlisted"):
        ex().spawn(["python3", "-c", "pass"])


def test_allowlisted_but_absent_program_is_reported(tmp_path: object) -> None:
    e = BoundedExecutor(allowed_programs=frozenset({"definitely-not-installed-lf"}))
    with pytest.raises(FileNotFoundError):
        e.run(["definitely-not-installed-lf"], timeout=1)


def test_packaged_script_runner_refuses_anything_but_a_regular_script(tmp_path: os.PathLike[str]) -> None:
    from pathlib import Path

    base = Path(tmp_path) / "scripts"
    base.mkdir()
    good = base / "ok.sh"
    good.write_text("echo ok\n")
    outside = Path(tmp_path) / "evil.sh"
    outside.write_text("echo evil\n")
    (base / "link.sh").symlink_to(outside)
    (base / "notes.txt").write_text("echo txt\n")
    (base / "dir.sh").mkdir()
    e = ex()
    for bad in (outside, base / "link.sh", base / "notes.txt", base / "dir.sh", base / ".." / "evil.sh"):
        with pytest.raises((SafetyViolation, FileNotFoundError)):
            e.run_packaged_script(bad, [], base, timeout=5)
    assert e.run_packaged_script(good, [], base, timeout=5).text().strip() == "ok"
    assert "bash" not in e.allowed  # the widening is undone


def test_nan_and_infinite_timeouts_are_refused() -> None:
    for t in (float("nan"), float("inf")):
        with pytest.raises(SafetyViolation):
            ex().run(["true"], timeout=t)
