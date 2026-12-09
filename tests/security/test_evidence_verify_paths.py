"""verify-evidence: every rejection path of the verifier yields a problem, never a crash (EVD-012/013).

Each case forges one property of an otherwise intact bundle. When the forgery touches a listed file,
SHA256SUMS is recomputed, so the check under test (not the checksum) is what must catch it.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import write_exp

import linuxforge.evidence.verify as verify
from linuxforge.core.lifecycle import Runner
from linuxforge.evidence.verify import verify_bundle
from linuxforge.evidence.writer import CAMPAIGN_FILES, new_run_id, to_json, write_bundle

pytestmark = pytest.mark.security


@pytest.fixture
def bundle(make_runner: Callable[..., Runner], catalogue_dir: Path) -> Path:
    write_exp(catalogue_dir)
    return Path(make_runner().run("EXP-001").evidence_path or "")


def resign(p: Path) -> None:
    """Recompute SHA256SUMS over every regular file (an attacker able to rewrite the bundle)."""
    names = sorted(f.name for f in p.iterdir() if f.name != "SHA256SUMS" and f.is_file())
    (p / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((p / n).read_bytes()).hexdigest()}  {n}\n" for n in names))


def edit_manifest(p: Path, change: Callable[[dict[str, Any]], Any]) -> None:
    m = json.loads((p / "manifest.json").read_text())
    change(m)
    (p / "manifest.json").write_text(json.dumps(m))
    resign(p)


def problems(p: Path) -> str:
    rep = verify_bundle(p)
    assert not rep.ok
    return " | ".join(rep.problems)


def test_too_many_entries(bundle: Path) -> None:
    for i in range(verify.MAX_ENTRIES):
        (bundle / f"extra{i}").write_bytes(b"")
    assert "too many entries" in problems(bundle)


def test_special_file_in_bundle(bundle: Path) -> None:
    os.mkfifo(bundle / "pipe")
    assert "pipe: special file not allowed" in problems(bundle)


def test_entry_vanishing_during_listing(bundle: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    real = os.stat

    def flaky(name: Any, *a: Any, **kw: Any) -> os.stat_result:
        if name == "stdout.log":
            raise FileNotFoundError(2, "No such file or directory")
        return real(name, *a, **kw)

    monkeypatch.setattr(verify.os, "stat", flaky)
    assert "stdout.log: cannot stat" in problems(bundle)


def test_non_ascii_checksum_file(bundle: Path) -> None:
    (bundle / "SHA256SUMS").write_bytes("é".encode() + (bundle / "SHA256SUMS").read_bytes())
    assert "unreadable or not ASCII" in problems(bundle)


def test_oversized_checksum_file(bundle: Path) -> None:
    (bundle / "SHA256SUMS").write_bytes(b"#" * (verify.MAX_SUMS_BYTES + 1) + b"\n")
    assert "exceeds" in problems(bundle)


@pytest.mark.parametrize(("name", "fragment"), [("SHA256SUMS", "invalid entry"), (".", "malformed")])
def test_checksum_entry_naming_itself_or_dot(bundle: Path, name: str, fragment: str) -> None:
    with open(bundle / "SHA256SUMS", "a") as fh:
        fh.write("0" * 64 + f"  {name}\n")
    assert fragment in problems(bundle)


def test_listed_file_too_large_is_unreadable(bundle: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verify, "MAX_EVIDENCE_FILE", 8)
    assert "unreadable" in problems(bundle)


def test_read_refuses_a_non_regular_file(tmp_path: Path) -> None:
    os.mkfifo(tmp_path / "f")
    dfd = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        with pytest.raises(OSError, match="not a regular file"):
            verify._read(dfd, "f", 10)
    finally:
        os.close(dfd)


def test_required_file_dropped_from_sums_and_disk(bundle: Path) -> None:
    (bundle / "stderr.log").unlink()
    edit_manifest(bundle, lambda m: m.update(files=[f for f in m["files"] if f["name"] != "stderr.log"]))
    assert "required file stderr.log missing" in problems(bundle)


def test_manifest_removed_entirely(bundle: Path) -> None:
    (bundle / "manifest.json").unlink()
    resign(bundle)
    assert "required file manifest.json missing" in problems(bundle)


def test_manifest_not_an_object(bundle: Path) -> None:
    (bundle / "manifest.json").write_text("[]")
    resign(bundle)
    assert "manifest is not an object" in problems(bundle)


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        (lambda m: m.update(kind="campaign"), "'kind' disagrees"),
        (lambda m: m.update(evidence_schema_version=99), "unsupported evidence_schema_version"),
        (lambda m: m.update(run_id="../x"), "malformed run_id"),
        (lambda m: m.update(files="all"), "'files' is not a list"),
        (lambda m: m["files"].append("x"), "malformed file entry"),
        (lambda m: m["files"].append(dict(m["files"][0])), "duplicate file entry"),
        (lambda m: m["files"].pop(), "file list differs"),
        (lambda m: m.update(missing=[{"name": "x"}]), "missing artefact must carry a name and a reason"),
        (lambda m: m.update(missing="none"), "missing artefact must carry a name and a reason"),
    ],
)
def test_manifest_forgeries(bundle: Path, change: Callable[[dict[str, Any]], Any], fragment: str) -> None:
    edit_manifest(bundle, change)
    assert fragment in problems(bundle)


def test_result_run_id_mismatch(bundle: Path) -> None:
    r = json.loads((bundle / "result.json").read_text())
    r["run_id"] = "20260101T000000Z-00000000"
    (bundle / "result.json").write_bytes(to_json(r))
    edit_manifest(bundle, lambda m: [f.update(sha256=hashlib.sha256((bundle / f["name"]).read_bytes()).hexdigest())
                                     for f in m["files"]])  # fmt: skip
    assert "result.json: run_id does not match manifest" in problems(bundle)


# ---------------------------------------------------------------- campaign bundles
def _campaign(root: Path, record: bytes | None = None, **extra: Any) -> Path:
    run_id = new_run_id()
    rec = {"campaign_id": run_id, "bench_id": "BENCH-03", "status": "PASS"}
    files = {n: b"x\n" for n in CAMPAIGN_FILES if n != "manifest.json"}
    files["campaign.json"] = record if record is not None else to_json(rec)
    return write_bundle(root, run_id, files, {"bench_id": "BENCH-03", "status": "PASS", **extra}, kind="campaign")


def test_campaign_bundle_verifies(tmp_path: Path) -> None:
    rep = verify_bundle(_campaign(tmp_path))
    assert rep.ok and rep.status == "PASS", rep.problems


@pytest.mark.parametrize(
    ("record", "fragment"),
    [
        (b'{"campaign_id": "x", "bench_id": "BENCH-03", "status": "MAYBE"}', "campaign.json: invalid status"),
        (b'{"campaign_id": "x", "bench_id": "BENCH-03", "status": "PASS"}', "campaign_id does not match"),
        (b'{"campaign_id": "x", "status": "PASS", "status": "FAIL"}', "campaign.json is corrupt"),
        (b"[1, 2]", "campaign.json: invalid status None"),
    ],
)
def test_campaign_record_forgeries(tmp_path: Path, record: bytes, fragment: str) -> None:
    assert fragment in problems(_campaign(tmp_path, record))


def test_campaign_manifest_contradicting_its_record(tmp_path: Path) -> None:
    p = _campaign(tmp_path)
    edit_manifest(p, lambda m: m.update(bench_id="BENCH-01"))
    assert "bench_id 'BENCH-01' contradicts campaign.json" in problems(p)


# ---------------------------------------------------------------- writer refusals
def _run_files() -> dict[str, bytes]:
    from linuxforge.evidence.writer import REQUIRED_FILES

    return {n: b"{}\n" for n in REQUIRED_FILES if n not in ("SHA256SUMS", "manifest.json")}


@pytest.mark.parametrize(
    ("files", "kind", "fragment"),
    [
        (None, "archive", "unknown bundle kind"),
        ({"manifest.json": b"{}"}, "run", "generated by the writer"),
        ({"result.json": b"x" * (16 * 1024 * 1024 + 1)}, "run", "exceeds"),
        ({"result.json": b"{}"}, "run", "bundle incomplete"),
    ],
)
def test_writer_refusals(tmp_path: Path, files: dict[str, bytes] | None, kind: str, fragment: str) -> None:
    from linuxforge.core.errors import EvidenceError

    payload = _run_files() | (files or {}) if fragment != "bundle incomplete" else (files or {})
    with pytest.raises(EvidenceError, match=fragment):
        write_bundle(tmp_path, new_run_id(), payload, {}, kind=kind)
    assert list(tmp_path.iterdir()) == []


def test_default_evidence_root_is_under_the_working_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from linuxforge.evidence.writer import default_evidence_root

    monkeypatch.chdir(tmp_path)
    assert default_evidence_root() == tmp_path / "evidence"


def test_discard_partial_leaves_foreign_content_and_never_raises(tmp_path: Path) -> None:
    from linuxforge.evidence.writer import _discard_partial

    partial = tmp_path / ".x.partial"
    (partial / "sub").mkdir(parents=True)
    (partial / "f").write_bytes(b"")
    _discard_partial(partial)  # the subdirectory is not removed, so rmdir fails quietly
    assert not (partial / "f").exists() and (partial / "sub").is_dir()
