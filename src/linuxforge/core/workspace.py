"""Project-owned native workspace (ADR-04; SAFE-01, NEG-03, NEG-04).

Design choices that keep the boundary simple and race-resistant:
* one directory per run: ``<state>/work/<run-id>/``, mode 0700, with an ownership marker file
  containing the run ID;
* a *flat* namespace: entries are single plain names (no ``/``, no ``..``), so traversal is
  impossible by construction rather than by string filtering;
* every access goes through a directory file descriptor with ``O_NOFOLLOW``/``dir_fd`` calls, so a
  symlink planted in the workspace is never followed and the directory cannot be swapped between
  check and use;
* an ownership ledger records every entry LinuxForge created; deletion is limited to ledger
  entries; teardown removes the directory only when nothing unrecorded remains.
Limitation (documented): a concurrent process running as the same user can still interfere with
files it can write; LinuxForge is not a sandbox against the invoking user.
"""

from __future__ import annotations

import contextlib
import errno
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path

from linuxforge.core.errors import SafetyViolation
from linuxforge.safety.guards import validate_plain_name

MARKER = ".linuxforge-owned"
MAX_FILE_BYTES = 1024 * 1024


def default_state_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "linuxforge"


@dataclass
class Workspace:
    root: Path
    run_id: str
    ledger: list[str] = field(default_factory=list)
    _fd: int | None = None

    @classmethod
    def create(cls, state_dir: Path, run_id: str) -> Workspace:
        validate_plain_name(run_id, "run id")
        work = state_dir / "work"
        work.mkdir(parents=True, exist_ok=True, mode=0o700)
        root = work / run_id
        os.mkdir(root, 0o700)  # fails if it already exists: never adopt a foreign directory
        ws = cls(root=root, run_id=run_id)
        ws._fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        fd = os.open(MARKER, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=ws._fd)
        with os.fdopen(fd, "w") as fh:
            fh.write(run_id + "\n")
        return ws

    @property
    def fd(self) -> int:
        if self._fd is None:
            raise SafetyViolation("workspace is closed")
        return self._fd

    def write_file(self, name: str, content: bytes, mode: int = 0o600) -> None:
        validate_plain_name(name, "workspace file name")
        if name == MARKER:
            raise SafetyViolation("the ownership marker cannot be written by operations")
        if len(content) > MAX_FILE_BYTES:
            raise SafetyViolation("workspace file larger than 1 MiB refused")
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode & 0o777, dir_fd=self.fd)
        self.ledger.append(name)
        with os.fdopen(fd, "wb") as fh:
            fh.write(content)

    def stat_entry(self, name: str) -> os.stat_result:
        validate_plain_name(name, "workspace file name")
        return os.stat(name, dir_fd=self.fd, follow_symlinks=False)

    def probe_access(self, name: str) -> tuple[bool, bool]:
        """Can this process open the entry for reading / for writing? Opens are not followed by any I/O,
        never truncate, never follow symlinks, and are closed immediately."""
        validate_plain_name(name, "workspace file name")
        if name not in self.ledger:
            raise SafetyViolation(f"{name!r} is not owned by this run")
        result = []
        for flags in (os.O_RDONLY, os.O_WRONLY):
            try:
                fd = os.open(name, flags | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=self.fd)
            except PermissionError:
                result.append(False)
                continue
            os.close(fd)
            result.append(True)
        return result[0], result[1]

    def chmod(self, name: str, mode: int) -> None:
        validate_plain_name(name, "workspace file name")
        if name not in self.ledger:
            raise SafetyViolation(f"{name!r} is not owned by this run")
        # O_PATH needs no read permission (a 0000 file can still be changed by its owner) and with
        # O_NOFOLLOW never resolves a symlink. The descriptor pins the inode that was checked; the
        # mode is applied through /proc/self/fd, which refers to exactly that inode.
        fd = os.open(name, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=self.fd)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise SafetyViolation(f"{name!r} is not a regular file")
            os.chmod(f"/proc/self/fd/{fd}", mode & 0o777)
        finally:
            os.close(fd)

    def remove(self, name: str) -> None:
        validate_plain_name(name, "workspace file name")
        if name not in self.ledger:
            raise SafetyViolation(f"refusing to delete {name!r}: not created by this run")
        with contextlib.suppress(FileNotFoundError):  # idempotent
            os.unlink(name, dir_fd=self.fd)
        self.ledger.remove(name)

    def teardown(self) -> list[str]:
        """Remove ledger entries, then the marker and directory. Returns leftovers (empty = clean)."""
        leftovers: list[str] = []
        for name in list(self.ledger):
            try:
                self.remove(name)
            except OSError as exc:
                leftovers.append(f"{name}: {exc.strerror}")
        if self._fd is None:
            return leftovers
        unexpected = [n for n in os.listdir(self.fd) if n != MARKER]
        if unexpected:
            leftovers.extend(f"{n}: not created by LinuxForge, left in place" for n in sorted(unexpected))
            return leftovers
        with contextlib.suppress(FileNotFoundError):
            os.unlink(MARKER, dir_fd=self.fd)
        os.close(self._fd)
        self._fd = None
        try:
            os.rmdir(self.root)
        except OSError as exc:
            if exc.errno != errno.ENOENT:
                leftovers.append(f"{self.root.name}: {exc.strerror}")
        return leftovers


def find_stale_workspaces(state_dir: Path) -> list[Path]:
    """Run directories that still carry a valid ownership marker (e.g. after SIGKILL)."""
    work = state_dir / "work"
    found: list[Path] = []
    if not work.is_dir() or work.is_symlink():
        return found
    for entry in sorted(work.iterdir()):
        marker = entry / MARKER
        if entry.is_symlink() or not entry.is_dir() or marker.is_symlink() or not marker.is_file():
            continue
        try:
            if marker.read_text().strip() == entry.name:
                found.append(entry)
        except OSError:
            continue
    return found


def remove_stale_workspace(path: Path) -> list[str]:
    """Remove a stale run directory created by LinuxForge.

    Without the original in-memory ledger, only regular files directly inside a directory whose
    marker names the directory are removed; anything else (subdirectories, symlinks, devices)
    is left in place and reported.
    """
    leftovers: list[str] = []
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with os.fdopen(os.open(MARKER, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)) as fh:
            if fh.read().strip() != path.name:
                return [f"{path.name}: marker does not match, left in place"]
        for name in os.listdir(fd):
            if name == MARKER:
                continue
            st = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISREG(st.st_mode):
                os.unlink(name, dir_fd=fd)
            else:
                leftovers.append(f"{path.name}/{name}: not a regular file, left in place")
        if not leftovers:
            os.unlink(MARKER, dir_fd=fd)
    finally:
        os.close(fd)
    if not leftovers:
        os.rmdir(path)
    return leftovers
