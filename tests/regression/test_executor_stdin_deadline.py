"""LF-REV-001 regression: stdin data must never stall the execution deadline, whatever the pipe size.

Before the fix the executor wrote all of ``stdin_data`` with a blocking write *before* its deadline loop,
relying on an assumed 64 KiB pipe. With a 4 KiB pipe and a child that never reads, ``run(timeout=0.2)``
did not return (external review LF-REV-001). Every test here forces 4 KiB pipes (checked with
F_GETPIPE_SZ) and runs under a pytest-timeout watchdog.
"""

from __future__ import annotations

import fcntl
import functools
import hashlib
import io
import os
import subprocess
import tarfile
import time
from pathlib import Path

import pytest

from linuxforge.core import executor
from linuxforge.core.executor import DEFAULT_ALLOWED_PROGRAMS, MAX_STDIN, TERM_GRACE, BoundedExecutor

pytestmark = [pytest.mark.regression, pytest.mark.security, pytest.mark.timeout(30)]

PIPE = 4096
F_GETPIPE_SZ = getattr(fcntl, "F_GETPIPE_SZ", 1032)


@pytest.fixture
def small_pipes(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Every pipe the executor creates is 4 KiB; returns the stdin pipe sizes actually observed."""
    seen: list[int] = []
    real = subprocess.Popen

    def popen(*args: object, **kwargs: object) -> subprocess.Popen[bytes]:
        proc = functools.partial(real, pipesize=PIPE)(*args, **kwargs)  # type: ignore[call-overload]
        if proc.stdin is not None:
            seen.append(fcntl.fcntl(proc.stdin.fileno(), F_GETPIPE_SZ))
        return proc  # type: ignore[no-any-return]

    monkeypatch.setattr(executor.subprocess, "Popen", popen)
    return seen


def _with_bash() -> BoundedExecutor:
    return BoundedExecutor(allowed_programs=DEFAULT_ALLOWED_PROGRAMS | {"bash"})


def test_non_reading_child_cannot_stall_the_deadline(small_pipes: list[int]) -> None:
    ex = BoundedExecutor()
    t0 = time.monotonic()
    r = ex.run(["sleep", "5"], timeout=0.3, stdin_data=b"X" * 60000)
    elapsed = time.monotonic() - t0
    assert small_pipes == [PIPE]  # the condition of the finding really held
    assert r.timed_out and not r.ok
    assert elapsed < 0.3 + TERM_GRACE + 1.0
    assert not ex.ledger.groups  # the group was terminated and reaped


def test_reading_child_receives_every_byte_through_partial_writes(small_pipes: list[int]) -> None:
    data = os.urandom(MAX_STDIN)  # 15 times the pipe capacity
    r = BoundedExecutor().run(["sha256sum"], timeout=20, stdin_data=data)
    assert small_pipes == [PIPE]
    assert r.ok, r.text("stderr")
    assert r.text().split()[0] == hashlib.sha256(data).hexdigest()


def test_output_before_input_does_not_deadlock(small_pipes: list[int]) -> None:
    """The child fills stdout and stderr before it reads stdin: all three streams must be serviced together."""
    data = os.urandom(50000)
    script = "head -c 120000 /dev/zero; head -c 30000 /dev/zero >&2; sha256sum"
    r = _with_bash().run(["bash", "-c", script], timeout=20, stdin_data=data)
    assert r.ok, r.text("stderr")
    assert len(r.stderr) == 30000
    assert r.stdout[:120000] == b"\0" * 120000
    assert r.stdout[120000:].split()[0].decode() == hashlib.sha256(data).hexdigest()


def test_child_that_exits_without_reading_is_epipe_not_an_error(small_pipes: list[int]) -> None:
    r = BoundedExecutor().run(["id", "-u"], timeout=10, stdin_data=b"Y" * 60000)
    assert r.ok and r.text().strip() == str(os.getuid())


def test_timeout_kills_the_whole_group_while_input_is_pending(small_pipes: list[int]) -> None:
    ex = _with_bash()
    # the leader prints its pid (= the process-group id) first, then leaves a background sleeper behind
    r = ex.run(["bash", "-c", "echo $$; sleep 30 & sleep 30"], timeout=0.5, stdin_data=b"Z" * 60000)
    pgid = int(r.text().split()[0])
    assert r.timed_out
    assert not executor._group_alive(pgid)  # leader and the background sleeper are both gone
    assert not ex.ledger.groups


def test_docker_cp_style_tar_stream_on_a_small_pipe(small_pipes: list[int], tmp_path: Path) -> None:
    """The lab copies credentials into containers as a tar stream on stdin (`docker cp - ...`)."""
    files = {"server.key": os.urandom(3000), "db_app_password": b"0123456789abcdef" * 4, "server.crt": os.urandom(2500)}
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name, data in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), 0o600
            tar.addfile(info, io.BytesIO(data))
    payload = buf.getvalue()
    assert len(payload) > PIPE
    r = BoundedExecutor().run(["tar", "-x", "-f", "-", "-C", str(tmp_path)], timeout=20, stdin_data=payload)
    assert r.ok, r.text("stderr")
    for name, data in files.items():
        assert (tmp_path / name).read_bytes() == data


def test_empty_input_is_closed_at_once() -> None:
    r = BoundedExecutor().run(["sha256sum"], timeout=10, stdin_data=b"")
    assert r.ok and r.text().split()[0] == hashlib.sha256(b"").hexdigest()
