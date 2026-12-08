"""Run provenance for evidence (EVD-004 experiment revision, EVD-005 source revision).

* The experiment revision is the SHA-256 of the exact definition bytes that were validated and run.
* The source revision is the Git commit of the LinuxForge checkout the code was loaded from, with a
  dirty flag for tracked changes. An installed wheel is not a Git checkout: then the commit is
  recorded as ``null`` with the reason, never guessed.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from linuxforge import __version__
from linuxforge.core.executor import BoundedExecutor

_SHA_RE = re.compile(r"^[0-9a-f]{40}([0-9a-f]{24})?$")


def definition_sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def source_revision(executor: BoundedExecutor | None = None, root: Path | None = None) -> dict[str, Any]:
    base = root or Path(__file__).resolve().parents[3]
    info: dict[str, Any] = {"tool_version": __version__, "git_commit": None, "git_dirty": None}
    if not (base / ".git").exists() or not (base / "src" / "linuxforge").is_dir():
        info["git_reason"] = "not running from a LinuxForge Git checkout (installed package)"
        return info
    ex = executor or BoundedExecutor()
    try:
        head = ex.run(["git", "-C", str(base), "rev-parse", "HEAD"], timeout=10)
        status = ex.run(["git", "-C", str(base), "status", "--porcelain", "--untracked-files=no"], timeout=10)
    except (OSError, FileNotFoundError) as exc:
        info["git_reason"] = f"git unavailable: {exc}"
        return info
    commit = head.text().strip()
    if not head.ok or not _SHA_RE.match(commit):
        info["git_reason"] = "git rev-parse failed"
        return info
    info["git_commit"] = commit
    info["git_dirty"] = bool(status.text().strip()) if status.ok else None
    return info
