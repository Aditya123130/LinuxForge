"""verify-evidence rejects tampering and never mutates the bundle (EVD-*, NEG-*)."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from tests.conftest import write_exp

from linuxforge.core.lifecycle import Runner
from linuxforge.evidence.verify import verify_bundle
from linuxforge.evidence.writer import write_bundle

pytestmark = pytest.mark.security


@pytest.fixture
def bundle(make_runner: Callable[..., Runner], catalogue_dir: Path, tmp_path: Path) -> Path:
    write_exp(catalogue_dir)
    src = Path(make_runner().run("EXP-001").evidence_path or "")
    dst = tmp_path / "copy" / src.name
    shutil.copytree(src, dst)
    return dst


def snapshot(p: Path) -> dict[str, tuple[str, int, int]]:
    out = {}
    for f in sorted(p.iterdir()):
        st = os.lstat(f)
        data = b"" if f.is_symlink() or f.is_dir() else f.read_bytes()
        out[f.name] = (hashlib.sha256(data).hexdigest(), st.st_mtime_ns, st.st_mode)
    return out


def resum(p: Path, name: str) -> None:
    """Attacker who also rewrites SHA256SUMS for a changed file."""
    lines = (p / "SHA256SUMS").read_text().splitlines()
    digest = hashlib.sha256((p / name).read_bytes()).hexdigest()
    (p / "SHA256SUMS").write_text(
        "".join(f"{digest}  {name}\n" if ln.endswith(f"  {name}") else ln + "\n" for ln in lines)
    )


def problems(p: Path) -> str:
    rep = verify_bundle(p)
    assert not rep.ok
    return " | ".join(rep.problems)


def test_intact_copy_verifies_with_rename_warning(bundle: Path) -> None:
    rep = verify_bundle(bundle)
    assert rep.ok and rep.files_checked == 11 and not rep.warnings  # incl. report.html (Day 5)
    renamed = bundle.with_name("renamed")
    bundle.rename(renamed)
    rep = verify_bundle(renamed)
    assert rep.ok and rep.warnings


def test_verification_never_mutates(bundle: Path) -> None:
    before = snapshot(bundle)
    verify_bundle(bundle)
    (bundle / "result.json").write_text("{}")
    tampered = snapshot(bundle)
    verify_bundle(bundle)
    assert snapshot(bundle) == tampered and set(before) == set(tampered)


def test_modified_content(bundle: Path) -> None:
    (bundle / "stdout.log").write_text("forged output\n")
    assert "SHA-256 mismatch" in problems(bundle)


def test_status_forgery_with_recomputed_hash_is_caught_by_manifest(bundle: Path) -> None:
    r = json.loads((bundle / "result.json").read_text())
    r["status"] = "PASS" if r["status"] != "PASS" else "FAIL"
    (bundle / "result.json").write_text(json.dumps(r))
    resum(bundle, "result.json")
    assert "disagrees" in problems(bundle)


def test_missing_file(bundle: Path) -> None:
    (bundle / "cleanup.json").unlink()
    assert "listed in SHA256SUMS but missing" in problems(bundle)


def test_missing_checksums(bundle: Path) -> None:
    (bundle / "SHA256SUMS").unlink()
    assert "SHA256SUMS missing" in problems(bundle)


def test_extra_unlisted_file(bundle: Path) -> None:
    (bundle / "extra.txt").write_text("smuggled")
    assert "not listed" in problems(bundle)


def test_corrupt_manifest(bundle: Path) -> None:
    (bundle / "manifest.json").write_text("{not json")
    resum(bundle, "manifest.json")
    assert "manifest.json is corrupt" in problems(bundle)


def test_invalid_result_status(bundle: Path) -> None:
    (bundle / "result.json").write_text(json.dumps({"status": "GREAT", "run_id": "x"}))
    assert "invalid status" in problems(bundle)


@pytest.mark.parametrize(
    ("line", "fragment"),
    [
        (f"{'0' * 64}  ../outside.txt\n", "traversal"),
        (f"{'0' * 64}  /etc/passwd\n", "traversal"),
        (f"{'0' * 64}  sub/file\n", "traversal"),
        ("not a checksum line\n", "malformed"),
        (f"{'0' * 64} *binary-mode.txt\n", "malformed"),
    ],
)
def test_malicious_checksum_lines(bundle: Path, line: str, fragment: str) -> None:
    with (bundle / "SHA256SUMS").open("a") as fh:
        fh.write(line)
    assert fragment in problems(bundle)


def test_duplicate_checksum_entries(bundle: Path) -> None:
    first = (bundle / "SHA256SUMS").read_text().splitlines()[0]
    with (bundle / "SHA256SUMS").open("a") as fh:
        fh.write(first + "\n")
    assert "duplicate" in problems(bundle)


def test_truncated_checksums(bundle: Path) -> None:
    data = (bundle / "SHA256SUMS").read_text()
    (bundle / "SHA256SUMS").write_text(data[:-1])
    assert "truncated" in problems(bundle)


def test_symlink_escape_inside_bundle(bundle: Path, tmp_path: Path) -> None:
    secret = tmp_path / "secret"
    secret.write_text("outside data")
    (bundle / "stdout.log").unlink()
    os.symlink(secret, bundle / "stdout.log")
    msg = problems(bundle)
    assert "symlink not allowed" in msg
    assert secret.read_text() == "outside data"


def test_subdirectory_rejected(bundle: Path) -> None:
    (bundle / "nested").mkdir()
    assert "subdirectory" in problems(bundle)


def test_bundle_path_symlink_rejected(bundle: Path, tmp_path: Path) -> None:
    link = tmp_path / "link"
    os.symlink(bundle, link)
    assert "symlink" in problems(link)


def test_not_a_directory(tmp_path: Path) -> None:
    f = tmp_path / "file"
    f.write_text("x")
    assert "cannot open" in problems(f)


def test_writer_refuses_overwrite_and_bad_names(tmp_path: Path) -> None:
    files = {
        n: b"{}"
        for n in (
            "environment.json",
            "experiment.yaml",
            "result.json",
            "stdout.log",
            "stderr.log",
            "assertions.json",
            "metrics.csv",
            "recovery.json",
            "cleanup.json",
        )
    }
    rid = "20261208T000000Z-0000abcd"
    write_bundle(tmp_path, rid, files, {})
    with pytest.raises(Exception, match="already exists"):
        write_bundle(tmp_path, rid, files, {})
    with pytest.raises(Exception, match="malformed run id"):
        write_bundle(tmp_path, "../evil", files, {})
    with pytest.raises(Exception, match="plain name"):
        write_bundle(tmp_path, "20261208T000000Z-0000abce", {**files, "../x": b""}, {})
    with pytest.raises(Exception, match="incomplete"):
        write_bundle(tmp_path, "20261208T000000Z-0000abcf", {"result.json": b"{}"}, {})
    with pytest.raises(Exception, match="protected"):
        write_bundle(Path("/dev/sda"), "20261208T000000Z-0000abcf", files, {})
    assert not list(tmp_path.glob(".*.partial"))


# ---------------------------------------------------------------- hardening campaign (2026-12-08): adversarial
def full_rewrite(p: Path, name: str, data: bytes) -> None:
    """Attacker who rewrites one record and recomputes *both* SHA256SUMS and the manifest's file list."""
    (p / name).write_bytes(data)
    manifest = json.loads((p / "manifest.json").read_text())
    for f in manifest["files"]:
        f["sha256"] = hashlib.sha256((p / f["name"]).read_bytes()).hexdigest()
    (p / "manifest.json").write_text(json.dumps(manifest))
    names = sorted(f.name for f in p.iterdir() if f.name != "SHA256SUMS")
    (p / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((p / n).read_bytes()).hexdigest()}  {n}\n" for n in names))


@pytest.mark.regression
def test_hrd_008_pathologically_nested_json_fails_verification_instead_of_crashing(bundle: Path) -> None:
    full_rewrite(bundle, "result.json", b"[" * 200_000 + b"]" * 200_000)
    rep = verify_bundle(bundle)
    assert not rep.ok and any("nested too deeply" in x for x in rep.problems)


@pytest.mark.regression
def test_hrd_009_duplicate_json_keys_are_rejected(bundle: Path) -> None:
    text = (bundle / "result.json").read_text()
    forged = text.replace('"status": "PASS"', '"status": "FAIL", "status": "PASS"', 1)
    assert forged != text
    full_rewrite(bundle, "result.json", forged.encode())
    rep = verify_bundle(bundle)
    assert not rep.ok and any("duplicate key 'status'" in x for x in rep.problems)


@pytest.mark.parametrize(("key", "value"), [("status", "FAIL"), ("experiment_id", "EXP-999")])
@pytest.mark.regression
def test_hrd_010_manifest_contradicting_its_record_is_rejected(bundle: Path, key: str, value: str) -> None:
    manifest = json.loads((bundle / "manifest.json").read_text())
    manifest[key] = value
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    full_rewrite(bundle, "result.json", (bundle / "result.json").read_bytes())  # sums now match again
    rep = verify_bundle(bundle)
    assert not rep.ok and any("contradicts result.json" in x for x in rep.problems)


@pytest.mark.regression
def test_hrd_011_history_index_uses_the_verified_bytes(bundle: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Swapping manifest.json after verification (TOCTOU) cannot change what doctor/coverage believe."""
    import linuxforge.evidence.index as index

    real_verify = index.verify_bundle

    def verify_then_swap(path: Path) -> object:
        rep = real_verify(path)
        m = json.loads((path / "manifest.json").read_text())
        m["experiment_id"] = "EXP-777"
        (path / "manifest.json").write_text(json.dumps(m))
        return rep

    monkeypatch.setattr(index, "verify_bundle", verify_then_swap)
    latest, problems = index.previously_verified(bundle.parent)
    assert "EXP-777" not in latest and "EXP-001" in latest and problems == []


def test_invalid_utf8_record_is_corrupt_not_a_crash(bundle: Path) -> None:
    full_rewrite(bundle, "result.json", b'{"status": "\xff\xfe"}')
    rep = verify_bundle(bundle)
    assert not rep.ok and any("result.json is corrupt" in x for x in rep.problems)


def test_report_renders_a_verified_bundle_with_hostile_json_safely(bundle: Path) -> None:
    """Assertions/cleanup records are not checked semantically by verify; the renderer must still not crash."""
    from linuxforge.evidence.report import render_run_report

    full_rewrite(bundle, "assertions.json", b"[" * 100_000 + b"]" * 100_000)
    rep = verify_bundle(bundle)
    assert rep.ok  # integrity is intact: the attacker recomputed every checksum (not authenticity)
    html = render_run_report(rep.contents, "test")
    assert b"<script" not in html.lower()
