"""Bounded subprocess execution (ADR-05; CORE-007, CORE-008, SAFE-02, NEG-07, NEG-09).

* argv lists only, never ``shell=True``; argv[0] must be an allowlisted program name and is
  resolved against a fixed system PATH (never the caller's PATH);
* minimal environment (PATH, LC_ALL=C), stdin closed, new session so the child and its
  descendants form one process group that LinuxForge owns;
* bounded stdin data (when given) is written non-blocking inside the same deadline loop as the
  output, so a child that never reads its input cannot stall the timeout, whatever the pipe size;
* output is read incrementally; when a stream exceeds its cap the process group is killed —
  output is never buffered without bound and truncated afterwards;
* a monotonic deadline is mandatory; on expiry the group gets SIGTERM, then SIGKILL;
* every spawned process group is recorded in the run's ownership ledger and removed when reaped,
  so interruption handling can terminate exactly the groups this run created and nothing else.
"""

from __future__ import annotations

import contextlib
import os
import re
import selectors
import shutil
import signal
import subprocess
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from linuxforge.core.errors import SafetyViolation

SAFE_PATH = "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
DEFAULT_OUTPUT_CAP = 256 * 1024
MAX_OUTPUT_CAP = 4 * 1024 * 1024
MAX_TIMEOUT = 300.0
MAX_ARGS = 64
MAX_ARG_LEN = 4096
TERM_GRACE = 2.0
LEADER_EXIT_DRAIN = 0.25

# Programs LinuxForge may execute at all. Operations narrow this further with fixed argv.
DEFAULT_ALLOWED_PROGRAMS = frozenset(
    {
        "uname", "git", "docker", "qemu-system-x86_64", "qemu-img", "id",
        # Day 2 read-only inspection and workspace tools (each used with argv fixed in code)
        "lscpu", "free", "ps", "uptime", "lsblk", "dpkg-query", "apt-cache", "who", "journalctl",
        "find", "grep", "df", "du", "sha256sum", "tar", "lsattr", "stat", "printenv", "sleep", "nice",
        # Day 3 lab credentials and the SSH client (argv fixed in linuxforge/lab; ssh -F /dev/null)
        "openssl", "ssh-keygen", "ssh",
        # Day 4 owned loopback responder for FLT-02 (argv fixed in code: nc -l -k 127.0.0.1 <port>)
        "nc",
    }
)  # fmt: skip
MAX_STDIN = 60 * 1024  # an input bound only; it is written non-blocking under the deadline (LF-REV-001)
LF_ENV_RE = re.compile(r"^LF_[A-Z0-9_]{1,32}$")


@dataclass
class ExecResult:
    argv: list[str]
    returncode: int | None
    stdout: bytes
    stderr: bytes
    stdout_truncated: bool
    stderr_truncated: bool
    timed_out: bool
    output_limit_exceeded: bool
    duration_ns: int
    # True when the command exited but left descendants in its process group, which were killed.
    descendants_killed: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out and not self.output_limit_exceeded

    def text(self, stream: str = "stdout") -> str:
        data = self.stdout if stream == "stdout" else self.stderr
        return data.decode("utf-8", errors="replace")


@dataclass
class ProcessLedger:
    """Process groups created by this run (the only ones it may ever signal)."""

    groups: set[int] = field(default_factory=set)

    def terminate_all(self, grace: float = TERM_GRACE) -> list[int]:
        """Terminate every still-registered group; returns groups that could not be confirmed gone."""
        for pgid in list(self.groups):
            _signal_group(pgid, signal.SIGTERM)
        self._wait_gone(grace)
        for pgid in list(self.groups):
            _signal_group(pgid, signal.SIGKILL)
        self._wait_gone(grace)
        return sorted(self.groups)

    def _wait_gone(self, grace: float) -> None:
        end = time.monotonic() + grace
        while self.groups:
            for pgid in list(self.groups):
                _reap_leader(pgid)
                if not _group_alive(pgid):
                    self.groups.discard(pgid)
            if not self.groups or time.monotonic() >= end:
                return
            time.sleep(0.05)


def _reap_leader(pgid: int) -> None:
    """Reap the group leader if it is our own exited child (a zombie still counts as a group member).

    Only a child of this process can be reaped, so this never touches anyone else's process."""
    with contextlib.suppress(ChildProcessError, OSError):
        os.waitpid(pgid, os.WNOHANG)


def _signal_group(pgid: int, sig: int) -> None:
    # ESRCH: the group is gone. EPERM: no member can be signalled by us, so the id now belongs to another
    # user's processes (our own run never changes uid: no setuid program is allowlisted) - never retry.
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(pgid, sig)


def _group_alive(pgid: int) -> bool:
    """True while a member of this group exists that *we* could signal (i.e. still one of ours)."""
    try:
        os.killpg(pgid, 0)
    except (ProcessLookupError, PermissionError):
        return False
    return True


def _feed_stdin(sel: selectors.BaseSelector, key: selectors.SelectorKey, pending: memoryview) -> memoryview:
    """Write as much pending stdin as the pipe accepts now; close it when done or when the reader is gone."""
    try:
        written = os.write(key.fd, pending[:65536])
    except BlockingIOError:  # spurious readiness: try again on the next event
        return pending
    except BrokenPipeError:  # the child closed its input or exited: the rest is discarded, as before
        written = len(pending)
    pending = pending[written:]
    if not pending:
        sel.unregister(key.fileobj)
        with contextlib.suppress(BrokenPipeError):
            key.fileobj.close()  # type: ignore[union-attr]
    return pending


class BoundedExecutor:
    def __init__(
        self,
        allowed_programs: frozenset[str] = DEFAULT_ALLOWED_PROGRAMS,
        ledger: ProcessLedger | None = None,
        search_path: str = SAFE_PATH,
    ) -> None:
        self.allowed = allowed_programs
        self.ledger = ledger if ledger is not None else ProcessLedger()
        self.search_path = search_path

    def resolve_program(self, name: str) -> str:
        if "/" in name or name not in self.allowed:
            raise SafetyViolation(f"program {name!r} is not allowlisted for execution")
        path = shutil.which(name, path=self.search_path)
        if path is None:
            raise FileNotFoundError(f"program {name!r} not found on the system PATH")
        return path

    def _env(self, extra_env: Mapping[str, str] | None) -> dict[str, str]:
        env = {"PATH": self.search_path, "LC_ALL": "C", "LANG": "C"}
        for key, value in (extra_env or {}).items():
            if key in {"HOME", "XDG_RUNTIME_DIR", "DOCKER_CONFIG"}:
                env[key] = value
            elif LF_ENV_RE.match(key) and isinstance(value, str) and len(value) <= 256 and "\x00" not in value:
                env[key] = value  # demonstration variables (EXP-004); never secrets
            else:
                raise SafetyViolation(f"environment variable {key!r} may not be passed to subprocesses")
        return env

    def spawn(self, argv: Sequence[str]) -> subprocess.Popen[bytes]:
        """Start a long-running owned process in its own process group (no I/O, recorded in the ledger).

        The caller must stop it (``stop_owned``); run cleanup terminates every ledger group anyway.
        """
        args = list(argv)
        if not args or len(args) > MAX_ARGS or any("\x00" in a or len(a) > MAX_ARG_LEN for a in args):
            raise SafetyViolation("invalid argv")
        exe = self.resolve_program(args[0])
        proc = subprocess.Popen(  # noqa: S603 - argv list, allowlisted absolute executable, no shell
            [exe, *args[1:]],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=self._env(None),
            close_fds=True,
            start_new_session=True,
        )
        self.ledger.groups.add(proc.pid)
        return proc

    def run_packaged_script(
        self,
        script: Path,
        args: Sequence[str],
        allowed_dir: Path,
        *,
        timeout: float,
        cwd: str | None = None,
        stdin_data: bytes | None = None,
    ) -> ExecResult:
        """Run one of LinuxForge's own Bash lab scripts (never a script named by YAML content).

        ``bash`` itself stays off the general allowlist; this method only accepts a regular,
        non-symlink ``*.sh`` file directly inside ``allowed_dir`` (the packaged script directory).
        """
        base = allowed_dir.resolve(strict=True)
        if script.is_symlink() or script.resolve(strict=True).parent != base or script.suffix != ".sh":
            raise SafetyViolation(f"{script.name!r} is not a packaged LinuxForge lab script")
        if not script.is_file():
            raise SafetyViolation(f"{script.name!r} is not a regular file")
        bash = shutil.which("bash", path=self.search_path)
        if bash is None:
            raise FileNotFoundError("bash not found on the system PATH")
        saved = self.allowed
        self.allowed = saved | {"bash"}
        try:
            return self.run(
                ["bash", "--norc", "--noprofile", str(script), *args],
                timeout=timeout,
                cwd=cwd,
                stdin_data=stdin_data,
            )
        finally:
            self.allowed = saved

    def stop_owned(self, proc: subprocess.Popen[bytes], grace: float = TERM_GRACE) -> int | None:
        """Terminate (if needed) and reap a process started by :meth:`spawn`; returns its returncode."""
        if proc.poll() is None:
            _signal_group(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=grace)
            except subprocess.TimeoutExpired:
                _signal_group(proc.pid, signal.SIGKILL)
                proc.wait(timeout=grace)
        if _group_alive(proc.pid):
            _signal_group(proc.pid, signal.SIGKILL)
        end = time.monotonic() + grace
        while _group_alive(proc.pid) and time.monotonic() < end:
            time.sleep(0.01)
        if not _group_alive(proc.pid):
            self.ledger.groups.discard(proc.pid)
        return proc.returncode

    def run(
        self,
        argv: Sequence[str],
        *,
        timeout: float,
        output_cap: int = DEFAULT_OUTPUT_CAP,
        cwd: str | None = None,
        extra_env: Mapping[str, str] | None = None,
        stdin_data: bytes | None = None,
    ) -> ExecResult:
        args = list(argv)
        if not args or len(args) > MAX_ARGS:
            raise SafetyViolation("argv must contain 1..64 entries")
        for a in args:
            if not isinstance(a, str) or "\x00" in a or len(a) > MAX_ARG_LEN:
                raise SafetyViolation("argv entries must be strings without NUL bytes and <= 4096 chars")
        if not (0 < timeout <= MAX_TIMEOUT):
            raise SafetyViolation(f"timeout must be in (0, {MAX_TIMEOUT}] seconds; unbounded execution refused")
        if not (0 < output_cap <= MAX_OUTPUT_CAP):
            raise SafetyViolation("output cap out of range")
        if stdin_data is not None and len(stdin_data) > MAX_STDIN:
            raise SafetyViolation(f"stdin data larger than {MAX_STDIN} bytes refused")
        exe = self.resolve_program(args[0])
        env = self._env(extra_env)

        start = time.monotonic_ns()
        deadline = time.monotonic() + timeout
        proc = subprocess.Popen(  # noqa: S603 - argv list, allowlisted absolute executable, no shell
            [exe, *args[1:]],
            stdin=subprocess.DEVNULL if stdin_data is None else subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            cwd=cwd,
            close_fds=True,
            start_new_session=True,
        )
        pgid = proc.pid  # start_new_session: the child leads its own process group
        self.ledger.groups.add(pgid)
        buffers = {"stdout": bytearray(), "stderr": bytearray()}
        truncated = {"stdout": False, "stderr": False}
        timed_out = limit_hit = descendants_killed = False
        sel = selectors.DefaultSelector()
        if proc.stdout is None or proc.stderr is None:  # pragma: no cover - PIPE always set
            raise RuntimeError("subprocess pipes were not created")
        sel.register(proc.stdout, selectors.EVENT_READ, "stdout")
        sel.register(proc.stderr, selectors.EVENT_READ, "stderr")
        # LF-REV-001: stdin is fed from the same loop, non-blocking, under the same deadline. A blocking
        # write before the loop could stall forever when the child does not read and the pipe is small.
        pending = memoryview(stdin_data or b"")
        if proc.stdin is not None:
            if pending:
                os.set_blocking(proc.stdin.fileno(), False)
                sel.register(proc.stdin, selectors.EVENT_WRITE, "stdin")
            else:
                proc.stdin.close()
        try:
            leader_exit: float | None = None
            while sel.get_map():
                now = time.monotonic()
                remaining = deadline - now
                if remaining <= 0:
                    timed_out = True
                    break
                # A descendant may keep the pipes open after the command itself has exited; drain
                # briefly, then stop waiting for EOF (the group is killed below).
                if leader_exit is None and proc.poll() is not None:
                    leader_exit = now
                if leader_exit is not None and now - leader_exit > LEADER_EXIT_DRAIN:
                    break
                for skey, _ in sel.select(timeout=min(remaining, 0.2)):
                    if skey.data == "stdin":
                        pending = _feed_stdin(sel, skey, pending)
                        continue
                    chunk = os.read(skey.fd, 65536)
                    if not chunk:
                        sel.unregister(skey.fileobj)
                        continue
                    name = skey.data
                    room = output_cap - len(buffers[name])
                    if len(chunk) > room:
                        buffers[name] += chunk[: max(room, 0)]
                        truncated[name] = True
                        limit_hit = True
                    else:
                        buffers[name] += chunk
                if limit_hit:
                    break
            if timed_out or limit_hit:
                _signal_group(pgid, signal.SIGTERM)
                try:
                    proc.wait(timeout=TERM_GRACE)
                except subprocess.TimeoutExpired:
                    _signal_group(pgid, signal.SIGKILL)
                    proc.wait(timeout=TERM_GRACE)
            else:
                try:
                    proc.wait(timeout=max(deadline - time.monotonic(), 0.01))
                except subprocess.TimeoutExpired:
                    timed_out = True
                    _signal_group(pgid, signal.SIGKILL)
                    proc.wait(timeout=TERM_GRACE)
            # Descendants that kept running after the leader exited belong to this group too.
            if _group_alive(pgid):
                descendants_killed = not (timed_out or limit_hit)
                _signal_group(pgid, signal.SIGKILL)
        finally:
            sel.close()
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                if stream is not None and not stream.closed:
                    with contextlib.suppress(OSError):  # an unread stdin buffer is empty: nothing to flush
                        stream.close()
            if proc.poll() is None:
                _signal_group(pgid, signal.SIGKILL)
                proc.wait()
            end = time.monotonic() + TERM_GRACE
            while _group_alive(pgid) and time.monotonic() < end:  # killed members are reaped asynchronously
                time.sleep(0.01)
            if not _group_alive(pgid):
                self.ledger.groups.discard(pgid)
        return ExecResult(
            argv=args,
            returncode=proc.returncode,
            stdout=bytes(buffers["stdout"]),
            stderr=bytes(buffers["stderr"]),
            stdout_truncated=truncated["stdout"],
            stderr_truncated=truncated["stderr"],
            timed_out=timed_out,
            output_limit_exceeded=limit_hit,
            duration_ns=time.monotonic_ns() - start,
            descendants_killed=descendants_killed,
        )
