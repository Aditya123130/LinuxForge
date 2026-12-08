"""Read-only evidence verification (`linuxforge verify-evidence`; EVD-*, NEG-*).

Never mutates the bundle: files are only opened ``O_RDONLY | O_NOFOLLOW`` relative to a directory
file descriptor; nothing is created, renamed, chmod-ed or deleted.

Rejected: missing or corrupt SHA256SUMS, malformed lines, duplicate entries, path separators or
traversal in names, symlinks/subdirectories/special files anywhere in the bundle, files not
listed in SHA256SUMS, listed files that are missing, hash mismatches, missing required files, a
corrupt or inconsistent manifest, and an invalid result status.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from linuxforge import EVIDENCE_SCHEMA_VERSION
from linuxforge.core.status import Status
from linuxforge.evidence.writer import CAMPAIGN_FILES, CHECKSUM_FILE, MAX_EVIDENCE_FILE, REQUIRED_FILES, RUN_ID_RE

_SUM_LINE = re.compile(r"^([0-9a-f]{64})  ([A-Za-z0-9][A-Za-z0-9._-]{0,63})$")
MAX_SUMS_BYTES = 64 * 1024
MAX_ENTRIES = 256


@dataclass
class VerifyReport:
    path: str
    ok: bool = False
    run_id: str | None = None
    status: str | None = None
    files_checked: int = 0
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    # bytes of every listed file whose hash matched, as read during verification (used by `report`
    # so the rendered view is exactly what was verified; never serialized)
    contents: dict[str, bytes] = field(default_factory=dict, repr=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "ok": self.ok,
            "run_id": self.run_id,
            "status": self.status,
            "files_checked": self.files_checked,
            "problems": self.problems,
            "warnings": self.warnings,
            "note": "integrity check only; SHA256SUMS is not a signature",
        }


def _reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key {key!r}")
        out[key] = value
    return out


def strict_json(data: bytes | str) -> Any:
    """Parse evidence JSON strictly: duplicate keys and pathological nesting are errors (ValueError).

    Duplicate keys would let two readers disagree about one record ("status": "FAIL", "status": "PASS");
    deep nesting would otherwise surface as RecursionError and crash the verifier instead of failing it."""
    try:
        return json.loads(data, object_pairs_hook=_reject_duplicates)
    except RecursionError:
        raise ValueError("JSON nested too deeply") from None


def _read(dfd: int, name: str, limit: int) -> bytes:
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=dfd)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(f"{name} is not a regular file")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise OSError(f"{name} exceeds {limit} bytes")
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def verify_bundle(path: Path) -> VerifyReport:
    rep = VerifyReport(path=str(path))
    p = rep.problems
    if path.is_symlink():
        p.append("bundle path is a symlink")
        return rep
    try:
        dfd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as exc:
        p.append(f"cannot open bundle directory: {exc.strerror}")
        return rep
    try:
        _verify(dfd, path, rep)
    finally:
        os.close(dfd)
    rep.ok = not p
    return rep


def _verify(dfd: int, path: Path, rep: VerifyReport) -> None:
    p = rep.problems
    names = os.listdir(dfd)
    if len(names) > MAX_ENTRIES:
        p.append(f"too many entries ({len(names)})")
        return
    present: set[str] = set()
    for name in sorted(names):
        try:
            st = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        except OSError as exc:  # removed or replaced while being verified
            p.append(f"{name}: cannot stat ({exc.strerror})")
            continue
        if stat.S_ISLNK(st.st_mode):
            p.append(f"{name}: symlink not allowed in a bundle")
        elif stat.S_ISDIR(st.st_mode):
            p.append(f"{name}: subdirectory not allowed in a bundle")
        elif not stat.S_ISREG(st.st_mode):
            p.append(f"{name}: special file not allowed in a bundle")
        else:
            present.add(name)

    if CHECKSUM_FILE not in present:
        p.append(f"{CHECKSUM_FILE} missing")
        return
    try:
        sums_raw = _read(dfd, CHECKSUM_FILE, MAX_SUMS_BYTES)
        sums_text = sums_raw.decode("ascii")
    except (OSError, UnicodeDecodeError) as exc:
        p.append(f"{CHECKSUM_FILE} unreadable or not ASCII: {exc}")
        return
    if not sums_text.endswith("\n") or not sums_text.strip():
        p.append(f"{CHECKSUM_FILE} is empty or truncated")
        return
    listed: dict[str, str] = {}
    for lineno, line in enumerate(sums_text.split("\n")[:-1], 1):
        m = _SUM_LINE.match(line)
        if not m:
            shown = line[:80].replace("\r", "\\r")
            reason = "path traversal or separator" if ("/" in line or ".." in line) else "malformed"
            p.append(f"{CHECKSUM_FILE} line {lineno}: {reason}: {shown!r}")
            continue
        digest, name = m.groups()
        if name in (".", "..") or name == CHECKSUM_FILE:
            p.append(f"{CHECKSUM_FILE} line {lineno}: invalid entry {name!r}")
            continue
        if name in listed:
            p.append(f"{CHECKSUM_FILE} line {lineno}: duplicate entry {name!r}")
            continue
        listed[name] = digest
    if p:
        return

    for name in sorted(present - set(listed) - {CHECKSUM_FILE}):
        p.append(f"{name}: present but not listed in {CHECKSUM_FILE}")
    contents: dict[str, bytes] = {}
    for name, digest in sorted(listed.items()):
        if name not in present:
            p.append(f"{name}: listed in {CHECKSUM_FILE} but missing")
            continue
        try:
            data = _read(dfd, name, MAX_EVIDENCE_FILE)
        except OSError as exc:
            p.append(f"{name}: unreadable ({exc})")
            continue
        rep.files_checked += 1
        if hashlib.sha256(data).hexdigest() != digest:
            p.append(f"{name}: SHA-256 mismatch (modified after the bundle was written)")
        else:
            rep.contents[name] = data  # only verified bytes are ever handed to a renderer
        contents[name] = data  # every file is still checked below, so all problems are reported
    is_campaign = "campaign.json" in listed
    for name in CAMPAIGN_FILES if is_campaign else REQUIRED_FILES:
        if name not in listed:
            p.append(f"required file {name} missing from bundle")
    if "manifest.json" not in contents:
        return

    try:
        manifest = strict_json(contents["manifest.json"])
        if not isinstance(manifest, dict):
            raise ValueError("manifest is not an object")
    except (ValueError, UnicodeDecodeError) as exc:
        p.append(f"manifest.json is corrupt: {exc}")
        return
    if is_campaign != (manifest.get("kind") == "campaign"):
        p.append("manifest.json: 'kind' disagrees with the files present (campaign.json)")
    if manifest.get("evidence_schema_version") != EVIDENCE_SCHEMA_VERSION:
        p.append(f"unsupported evidence_schema_version {manifest.get('evidence_schema_version')!r}")
    run_id = manifest.get("run_id")
    if not isinstance(run_id, str) or not RUN_ID_RE.match(run_id):
        p.append("manifest.json: malformed run_id")
    else:
        rep.run_id = run_id
        if path.name != run_id:
            rep.warnings.append(f"directory name {path.name!r} differs from run_id (bundle was copied or renamed)")
    mfiles = manifest.get("files")
    if not isinstance(mfiles, list):
        p.append("manifest.json: 'files' is not a list")
    else:
        seen: set[str] = set()
        for entry in mfiles:
            if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
                p.append("manifest.json: malformed file entry")
                continue
            n = entry["name"]
            if n in seen:
                p.append(f"manifest.json: duplicate file entry {n!r}")
            seen.add(n)
            if listed.get(n) != entry.get("sha256"):
                p.append(f"manifest.json: entry {n!r} disagrees with {CHECKSUM_FILE}")
        expected = set(listed) - {"manifest.json"}
        if seen != expected:
            p.append(
                f"manifest.json: file list differs from {CHECKSUM_FILE} "
                f"(only in manifest={sorted(seen - expected)}, only in sums={sorted(expected - seen)})"
            )
    missing = manifest.get("missing", [])
    if not isinstance(missing, list) or any(
        not isinstance(m, dict) or not m.get("name") or not m.get("reason") for m in missing
    ):
        p.append("manifest.json: every missing artefact must carry a name and a reason")

    if is_campaign and "campaign.json" in contents:
        try:
            campaign = strict_json(contents["campaign.json"])
            status = campaign.get("status") if isinstance(campaign, dict) else None
            if status not in {s.value for s in Status}:
                p.append(f"campaign.json: invalid status {status!r}")
            else:
                rep.status = status
            if isinstance(campaign, dict) and run_id and campaign.get("campaign_id") != run_id:
                p.append("campaign.json: campaign_id does not match manifest")
            _agree(p, manifest, "status", campaign, "status", "campaign.json")
            _agree(p, manifest, "bench_id", campaign, "bench_id", "campaign.json")
        except (ValueError, UnicodeDecodeError) as exc:
            p.append(f"campaign.json is corrupt: {exc}")
    if "result.json" in contents:
        try:
            result = strict_json(contents["result.json"])
            status = result.get("status") if isinstance(result, dict) else None
            if status not in {s.value for s in Status}:
                p.append(f"result.json: invalid status {status!r}")
            else:
                rep.status = status
            if isinstance(result, dict) and run_id and result.get("run_id") != run_id:
                p.append("result.json: run_id does not match manifest")
            _agree(p, manifest, "status", result, "status", "result.json")
            _agree(p, manifest, "experiment_id", result, "experiment", "result.json")
        except (ValueError, UnicodeDecodeError) as exc:
            p.append(f"result.json is corrupt: {exc}")


def _agree(p: list[str], manifest: dict[str, Any], mkey: str, record: Any, rkey: str, what: str) -> None:
    """Contradictory metadata is a problem: the manifest's summary must match the record it summarises."""
    if mkey in manifest and isinstance(record, dict) and record.get(rkey) != manifest[mkey]:
        p.append(f"manifest.json: {mkey} {manifest[mkey]!r} contradicts {what} {rkey} {record.get(rkey)!r}")
