"""Project-owned native workspace (ADR-04; SAFE-01, NEG-03, NEG-04).

Design choices that keep the boundary simple and race-resistant:
* one directory per run: ``<state>/work/<run-id>/``, mode 0700, with an ownership marker file
  containing the run ID;
* entries are relative paths of at most ``MAX_DEPTH`` plain components (no ``..``, no absolute
  paths, no empty components), so traversal is impossible by construction rather than by string
  filtering; every intermediate directory is opened with ``O_DIRECTORY|O_NOFOLLOW``;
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
import ctypes
import errno
import os
import stat
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from linuxforge.core.errors import SafetyViolation
from linuxforge.safety.guards import validate_plain_name

MARKER = ".linuxforge-owned"
MAX_FILE_BYTES = 1024 * 1024
MAX_DEPTH = 4
MAX_ENTRIES = 256


def split_rel(path: str, what: str = "workspace path") -> list[str]:
    """Validate a workspace-relative path and return its components."""
    if not isinstance(path, str) or not path or path.startswith("/") or "//" in path or path.endswith("/"):
        raise SafetyViolation(f"invalid {what} {path!r}: must be a relative path of plain names")
    parts = path.split("/")
    if len(parts) > MAX_DEPTH:
        raise SafetyViolation(f"invalid {what} {path!r}: deeper than {MAX_DEPTH} components")
    for part in parts:
        validate_plain_name(part, what)
    if parts[0] == MARKER:
        raise SafetyViolation("the ownership marker cannot be used by operations")
    return parts


def default_state_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / "linuxforge"


_RENAME_NOREPLACE = 1  # <linux/fs.h>


def _load_renameat2() -> Callable[[int, bytes, int, bytes, int], int] | None:
    try:
        fn = ctypes.CDLL(None, use_errno=True).renameat2  # glibc >= 2.28, musl >= 1.2.5
    except (AttributeError, OSError):
        return None
    fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    fn.restype = ctypes.c_int
    return fn


_RENAMEAT2 = _load_renameat2()


def rename_noreplace(src_dir_fd: int, src: str, dst_dir_fd: int, dst: str) -> None:
    """``renameat2(..., RENAME_NOREPLACE)``: FileExistsError if ``dst`` exists, checked atomically.

    There is deliberately no fallback to plain ``rename`` (which would replace a destination): where the
    C library or the filesystem cannot provide the atomic semantics, the rename is refused.
    """
    if _RENAMEAT2 is None:
        raise SafetyViolation("atomic no-replace rename (renameat2) is unavailable here; rename refused")
    if _RENAMEAT2(src_dir_fd, os.fsencode(src), dst_dir_fd, os.fsencode(dst), _RENAME_NOREPLACE) == 0:
        return
    err = ctypes.get_errno()
    if err == errno.EEXIST:
        raise FileExistsError(err, os.strerror(err), dst)
    if err in (errno.EINVAL, errno.ENOSYS, errno.EOPNOTSUPP):
        raise SafetyViolation(f"this filesystem cannot rename without replacing ({os.strerror(err)}); rename refused")
    raise OSError(err, os.strerror(err), dst)


@dataclass
class Workspace:
    root: Path
    run_id: str
    ledger: list[str] = field(default_factory=list)  # creation order; relative paths
    kinds: dict[str, str] = field(default_factory=dict)  # path -> "file" | "dir" | "link"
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

    # ------------------------------------------------------------------ path plumbing
    def _open_parent(self, parts: list[str]) -> int:
        """Descriptor of the directory holding ``parts[-1]``; caller closes it if it is not ``self.fd``."""
        fd = self.fd
        for comp in parts[:-1]:
            nfd = os.open(comp, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            if fd != self.fd:
                os.close(fd)
            fd = nfd
        return fd

    def _close(self, fd: int) -> None:
        if fd != self.fd:
            os.close(fd)

    def _record(self, path: str, kind: str) -> None:
        if len(self.ledger) >= MAX_ENTRIES:
            raise SafetyViolation(f"workspace entry limit ({MAX_ENTRIES}) reached")
        self.ledger.append(path)
        self.kinds[path] = kind

    def _require_owned(self, path: str) -> list[str]:
        parts = split_rel(path)
        if path not in self.ledger:
            raise SafetyViolation(f"{path!r} is not owned by this run (not created by this run)")
        return parts

    def _new_entry(self, path: str) -> list[str]:
        parts = split_rel(path)
        if path in self.ledger:
            raise SafetyViolation(f"{path!r} already exists in the workspace")
        if len(parts) > 1 and self.kinds.get("/".join(parts[:-1])) != "dir":
            raise SafetyViolation(f"parent of {path!r} is not a directory created by this run")
        return parts

    # ------------------------------------------------------------------ creation
    def write_file(self, name: str, content: bytes, mode: int = 0o600) -> None:
        parts = self._new_entry(name)
        if len(content) > MAX_FILE_BYTES:
            raise SafetyViolation("workspace file larger than 1 MiB refused")
        pfd = self._open_parent(parts)
        try:
            fd = os.open(
                parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode & 0o777, dir_fd=pfd
            )
        finally:
            self._close(pfd)
        self._record(name, "file")
        with os.fdopen(fd, "wb") as fh:
            fh.write(content)

    def mkdir(self, path: str, mode: int = 0o700) -> None:
        parts = self._new_entry(path)
        pfd = self._open_parent(parts)
        try:
            os.mkdir(parts[-1], mode & 0o777, dir_fd=pfd)
        finally:
            self._close(pfd)
        self._record(path, "dir")

    def symlink(self, target: str, path: str) -> None:
        """Create a symlink whose target is a relative path *inside its own directory tree*."""
        split_rel(target, "symlink target")
        parts = self._new_entry(path)
        pfd = self._open_parent(parts)
        try:
            os.symlink(target, parts[-1], dir_fd=pfd)
        finally:
            self._close(pfd)
        self._record(path, "link")

    def hardlink(self, src: str, path: str) -> None:
        sparts = self._require_owned(src)
        if self.kinds[src] != "file":
            raise SafetyViolation("hard links are only created to regular files of this run")
        parts = self._new_entry(path)
        sfd, dfd = self._open_parent(sparts), self._open_parent(parts)
        try:
            os.link(sparts[-1], parts[-1], src_dir_fd=sfd, dst_dir_fd=dfd, follow_symlinks=False)
        finally:
            self._close(sfd)
            self._close(dfd)
        self._record(path, "file")

    def copy(self, src: str, path: str) -> None:
        self.write_file(path, self.read_bytes(src), mode=0o600)

    def rename(self, src: str, path: str) -> None:
        """Move an owned entry to a new name; an existing destination is never replaced (atomically)."""
        sparts = self._require_owned(src)
        parts = self._new_entry(path)
        if self.kinds[src] == "dir" and (path + "/").startswith(src + "/"):
            raise SafetyViolation("cannot move a directory into itself")
        sfd, dfd = self._open_parent(sparts), self._open_parent(parts)
        try:
            # The destination is new in the ledger, so anything found there is foreign. The kernel checks
            # and renames in one step (RENAME_NOREPLACE); a separate stat + rename could overwrite a file
            # created in between (LF-REV-003).
            try:
                rename_noreplace(sfd, sparts[-1], dfd, parts[-1])
            except FileExistsError:
                raise SafetyViolation(f"{path!r} exists but was not created by this run; not overwritten") from None
        finally:
            self._close(sfd)
            self._close(dfd)
        prefix = src + "/"
        for i, entry in enumerate(self.ledger):
            if entry == src or entry.startswith(prefix):
                moved = path + entry[len(src) :]
                self.kinds[moved] = self.kinds.pop(entry)
                self.ledger[i] = moved

    # ------------------------------------------------------------------ inspection
    def stat_entry(self, name: str) -> os.stat_result:
        parts = split_rel(name)
        pfd = self._open_parent(parts)
        try:
            return os.stat(parts[-1], dir_fd=pfd, follow_symlinks=False)
        finally:
            self._close(pfd)

    def readlink(self, path: str) -> str:
        parts = self._require_owned(path)
        pfd = self._open_parent(parts)
        try:
            return os.readlink(parts[-1], dir_fd=pfd)
        finally:
            self._close(pfd)

    def resolve_link(self, path: str) -> str | None:
        """Workspace path a symlink of this run points to, or None if it would leave its directory."""
        target = self.readlink(path)
        try:
            tparts = split_rel(target)
        except SafetyViolation:
            return None
        return "/".join(path.split("/")[:-1] + tparts)

    def read_bytes(self, path: str, *, follow: bool = False, limit: int = MAX_FILE_BYTES) -> bytes:
        """Read a regular file of this run. ``follow`` resolves one symlink level inside the workspace."""
        if follow and self.kinds.get(path) == "link":
            resolved = self.resolve_link(path)
            if resolved is None:
                raise SafetyViolation(f"symlink {path!r} points outside its directory; not followed")
            if resolved not in self.ledger:
                self.stat_entry(resolved)  # FileNotFoundError: the link is dangling
                raise SafetyViolation(f"symlink {path!r} points to {resolved!r}, which this run did not create")
            path = resolved
        parts = self._require_owned(path)
        pfd = self._open_parent(parts)
        try:
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=pfd)
        finally:
            self._close(pfd)
        with os.fdopen(fd, "rb") as fh:
            if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                raise SafetyViolation(f"{path!r} is not a regular file")
            data = fh.read(limit + 1)
        if len(data) > limit:
            raise SafetyViolation(f"{path!r} is larger than {limit} bytes")
        return data

    def append(self, path: str, content: bytes) -> None:
        parts = self._require_owned(path)
        if self.kinds[path] != "file":
            raise SafetyViolation(f"{path!r} is not a regular file of this run")
        pfd = self._open_parent(parts)
        try:
            # O_NONBLOCK: a FIFO swapped in by another process fails (ENXIO) instead of blocking forever
            flags = os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
            fd = os.open(parts[-1], flags, dir_fd=pfd)
        finally:
            self._close(pfd)
        with os.fdopen(fd, "ab") as fh:
            if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                raise SafetyViolation(f"{path!r} is not a regular file")
            if os.fstat(fh.fileno()).st_size + len(content) > MAX_FILE_BYTES:
                raise SafetyViolation("workspace file larger than 1 MiB refused")
            fh.write(content)

    def replace_content(self, path: str, content: bytes) -> None:
        """Overwrite an owned regular file in place (recovery from a snapshot); never follows links."""
        parts = self._require_owned(path)
        if self.kinds[path] != "file":
            raise SafetyViolation(f"{path!r} is not a regular file of this run")
        if len(content) > MAX_FILE_BYTES:
            raise SafetyViolation("workspace file larger than 1 MiB refused")
        pfd = self._open_parent(parts)
        try:
            # O_NONBLOCK: a FIFO swapped in by another process fails (ENXIO) instead of blocking
            flags = os.O_WRONLY | os.O_TRUNC | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
            fd = os.open(parts[-1], flags, dir_fd=pfd)
        finally:
            self._close(pfd)
        with os.fdopen(fd, "wb") as fh:
            if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                raise SafetyViolation(f"{path!r} is not a regular file")
            fh.write(content)

    def probe_access(self, name: str) -> tuple[bool, bool]:
        """Can this process open the entry for reading / for writing? Opens are not followed by any I/O,
        never truncate, never follow symlinks, and are closed immediately."""
        parts = self._require_owned(name)
        result = []
        pfd = self._open_parent(parts)
        try:
            for flags in (os.O_RDONLY, os.O_WRONLY):
                try:
                    fd = os.open(parts[-1], flags | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=pfd)
                except PermissionError:
                    result.append(False)
                    continue
                os.close(fd)
                result.append(True)
        finally:
            self._close(pfd)
        return result[0], result[1]

    def walk(self) -> list[str]:
        """Every entry of this run that still exists, sorted."""
        out = []
        for path in self.ledger:
            try:
                self.stat_entry(path)
            except FileNotFoundError:
                continue
            out.append(path)
        return sorted(out)

    def adopt(self, path: str) -> list[str]:
        """Record entries that a LinuxForge-packaged tool created below the owned directory ``path``.

        Regular files, directories and symlinks (never followed) are added to the ledger so cleanup
        removes them; anything else is refused. Returns the newly recorded paths.
        """
        self._require_owned(path)
        if self.kinds[path] != "dir":
            raise SafetyViolation(f"{path!r} is not a directory of this run")
        added: list[str] = []

        def walk(rel: str) -> None:
            parts = split_rel(rel)
            pfd = self._open_parent([*parts, "x"])  # descriptor of ``rel`` itself
            try:
                names = sorted(os.listdir(pfd))
                for name in names:
                    child = f"{rel}/{name}"
                    st = os.stat(name, dir_fd=pfd, follow_symlinks=False)
                    if child in self.ledger:
                        kind = self.kinds[child]
                    elif stat.S_ISREG(st.st_mode):
                        kind = "file"
                    elif stat.S_ISDIR(st.st_mode):
                        kind = "dir"
                    elif stat.S_ISLNK(st.st_mode):
                        kind = "link"
                    else:
                        raise SafetyViolation(f"{child!r} is a special file; not adopted")
                    if child not in self.ledger:
                        split_rel(child)  # depth and name rules apply to adopted entries too
                        self._record(child, kind)
                        added.append(child)
                    if kind == "dir":
                        walk(child)
            finally:
                self._close(pfd)

        walk(path)
        return added

    # ------------------------------------------------------------------ metadata changes
    def chmod(self, name: str, mode: int) -> None:
        parts = self._require_owned(name)
        # O_PATH needs no read permission (a 0000 file can still be changed by its owner) and with
        # O_NOFOLLOW never resolves a symlink. The descriptor pins the inode that was checked; the
        # mode is applied through /proc/self/fd, which refers to exactly that inode.
        pfd = self._open_parent(parts)
        try:
            fd = os.open(parts[-1], os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=pfd)
        finally:
            self._close(pfd)
        try:
            st = os.fstat(fd)
            if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
                raise SafetyViolation(f"{name!r} is not a regular file or directory")
            os.chmod(f"/proc/self/fd/{fd}", mode & 0o777)
        finally:
            os.close(fd)

    def chgrp(self, name: str, gid: int) -> None:
        """Change the group of an owned entry to one of this process's own groups (never chown)."""
        parts = self._require_owned(name)
        if gid not in {os.getegid(), *os.getgroups()}:
            raise SafetyViolation(f"gid {gid} is not one of this process's groups")
        pfd = self._open_parent(parts)
        try:
            os.chown(parts[-1], -1, gid, dir_fd=pfd, follow_symlinks=False)
        finally:
            self._close(pfd)

    def try_chown(self, name: str, uid: int) -> int:
        """Attempt to give an owned entry away; returns 0 on success or the errno (EPERM expected)."""
        parts = self._require_owned(name)
        pfd = self._open_parent(parts)
        try:
            os.chown(parts[-1], uid, -1, dir_fd=pfd, follow_symlinks=False)
        except PermissionError as exc:
            return exc.errno or errno.EPERM
        finally:
            self._close(pfd)
        return 0

    # ------------------------------------------------------------------ removal
    def remove(self, name: str) -> None:
        parts = split_rel(name)
        if name not in self.ledger:
            raise SafetyViolation(f"refusing to delete {name!r}: not created by this run")
        if self.kinds.get(name) == "dir" and any(e.startswith(name + "/") for e in self.ledger):
            raise SafetyViolation(f"directory {name!r} still holds entries of this run")
        try:
            pfd = self._open_parent(parts)
        except FileNotFoundError:
            pfd = None  # parent already gone: nothing left to delete
        if pfd is not None:
            try:
                with contextlib.suppress(FileNotFoundError):  # idempotent
                    if self.kinds.get(name) == "dir":
                        os.rmdir(parts[-1], dir_fd=pfd)
                    else:
                        os.unlink(parts[-1], dir_fd=pfd)
            finally:
                self._close(pfd)
        self.ledger.remove(name)
        self.kinds.pop(name, None)

    def teardown(self) -> list[str]:
        """Remove ledger entries, then the marker and directory. Returns leftovers (empty = clean)."""
        leftovers: list[str] = []
        # An experiment (or an interrupted one) may have left one of this run's directories 0500 or 0000;
        # the run owns it, so give the owner rwx back before removing its entries (best effort).
        for name in self.ledger:
            if self.kinds.get(name) == "dir":
                with contextlib.suppress(OSError, SafetyViolation):
                    self.chmod(name, 0o700)
        for name in reversed(list(self.ledger)):  # children before their directories
            try:
                self.remove(name)
            except (OSError, SafetyViolation) as exc:
                leftovers.append(f"{name}: {getattr(exc, 'strerror', None) or exc}")
        if self._fd is None:
            return leftovers
        if self.ledger:  # entries of this run that could not be removed are already reported above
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


MAX_MARKER_BYTES = 256


def _read_marker(dir_fd: int) -> str | None:
    """The ownership marker's text, or None if it is not a small regular file (never blocks, never follows)."""
    try:
        fd = os.open(MARKER, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=dir_fd)
    except OSError:
        return None
    with os.fdopen(fd, "rb") as fh:
        if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
            return None
        data = fh.read(MAX_MARKER_BYTES + 1)
    if len(data) > MAX_MARKER_BYTES:
        return None
    return data.decode("utf-8", errors="replace").strip()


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
            dfd = os.open(entry, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        except OSError:
            continue
        try:
            if _read_marker(dfd) == entry.name:
                found.append(entry)
        finally:
            os.close(dfd)
    return found


def _purge_dir(dfd: int, rel: str, depth: int, leftovers: list[str]) -> None:
    """Remove regular files, symlinks (never followed) and directories below ``dfd``."""
    for name in os.listdir(dfd):
        if depth == 0 and name == MARKER:
            continue
        st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        if stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):
            os.unlink(name, dir_fd=dfd)
        elif stat.S_ISDIR(st.st_mode) and depth < MAX_DEPTH:
            # An experiment may have left it 0500 or 0000: O_PATH needs no permission on the directory and
            # pins the inode; the mode is reset through it before the directory is opened for listing.
            pin = os.open(name, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dfd)
            try:
                os.chmod(f"/proc/self/fd/{pin}", 0o700)
                sub = os.open(f"/proc/self/fd/{pin}", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            finally:
                os.close(pin)
            try:
                _purge_dir(sub, f"{rel}/{name}", depth + 1, leftovers)
            finally:
                os.close(sub)
            if not any(x.startswith(f"{rel}/{name}/") for x in leftovers):
                os.rmdir(name, dir_fd=dfd)
        else:
            leftovers.append(f"{rel}/{name}: not a regular file, symlink or directory, left in place")


def remove_stale_workspace(path: Path) -> list[str]:
    """Remove a stale run directory created by LinuxForge.

    Without the original in-memory ledger, only regular files, symlinks (unlinked, never followed)
    and directories (up to MAX_DEPTH) inside a directory whose marker names the directory are
    removed; anything else (devices, FIFOs, sockets) is left in place and reported.
    """
    leftovers: list[str] = []
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if _read_marker(fd) != path.name:
            return [f"{path.name}: marker missing, not a small regular file, or does not match; left in place"]
        _purge_dir(fd, path.name, 0, leftovers)
        if not leftovers:
            os.unlink(MARKER, dir_fd=fd)
    finally:
        os.close(fd)
    if not leftovers:
        os.rmdir(path)
    return leftovers
