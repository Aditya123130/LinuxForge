# LinuxForge 1.0.0: final release artifacts (local; not published)

Everything below was built on the release host. Nothing was uploaded, tagged or pushed.

## Source identity

| | |
|---|---|
| Version | 1.0.0 |
| Branch | `day7/release` (`main` is fast-forwarded locally to the same head) |
| Final qualified source (G7 r2, clean tree) | `502a959` |
| **Review source commit** (the archive) | **`ce6235a226956fd9bae15fbaf012be708868b792`** |
| Review source tree | `44ae2e5821140b297b327c02fc8724e6e6cd0fbf` |

**What changed between `502a959` and `ce6235a`:**
- documents and records only;
- the hardening of the packaging script `scripts/review_archive.sh`.

Product source (`src`, `tests`, `laboratories`, `experiments`, `pyproject.toml`, `requirements.lock`) is identical. To check:

```bash
git diff --stat 502a959 ce6235a -- src tests laboratories experiments pyproject.toml requirements.lock
```

The expected output is empty.

## Independent review archive

| | |
|---|---|
| File | `dist/review/LinuxForge_1.0.0_Independent_Review_Source.zip` (git-ignored; hand it over out of band) |
| SHA-256 | `0fecc24d4cfdcfb7ae966cf7256de5935609d0bf9d3e6e9cbb96e0f03192f7ee` (also in `dist/review/…zip.sha256`) |
| Size | 14,395,452 bytes, 498 files, prefix `LinuxForge-1.0.0/` |
| Built by | `bash scripts/review_archive.sh ce6235a dist/review` (`git archive` of the commit). The ZIP comment is the commit hash |
| Manifest | `docs/release/final/review_archive_manifest.txt` |

**Verification:**
- 498/498 files match the commit's blobs, with no extras.
- Two builds within the script and a second separate run were all byte-identical.
- Scan: 0 private keys or tokens, 0 files naming this host's user, host or home path, and 0 excluded file kinds.
- From the extracted archive, 13 evidence bundles and campaigns verify, and its own tests pass (1,089 passed, 28 explained skips, 0 failed).
- A planted fake key in a throwaway clone was detected: the script reported 1 file and exited non-zero.

**Excluded by construction (not tracked):**
- `.venv/`, `dist/`, caches;
- lab state and generated secrets;
- VM images;
- local evidence runs;
- the governing PDFs;
- untracked files.

**Kept, for the owner to decide:** the repository origin naming the owner's GitHub account, in `CONTRIBUTING.md`, `PHASE_0_FINAL_REPORT.md` and `docs/phase0/closure_verification_2026-12-08.txt`. Also the WSL NAT subnet and gateway in the Phase 0 probe records; the host's own addresses there are redacted. Removing them would make the archive differ from the commit.

## Package artifacts (built by G7 r2 from `502a959`)

| File | SHA-256 |
|---|---|
| `dist/linuxforge-1.0.0-py3-none-any.whl` | `b77e92c1f3bf424e08bf207f238c8882e0645c2fbc6a9a8ecf873b4a1842bd19` |
| `dist/linuxforge-1.0.0.tar.gz` | `9b396d1ee2b0dbca837b2248056d68e7996a3446c9302088e1ebe0b3c8a66e47` |
| `docs/release/sbom.cdx.json` (CycloneDX 1.5, 15 runtime components) | `827a921f070f34f244c06aac14f0c58450b4f628c2340fc7046fc692d2ca426b` |

**Reproducibility:**
- Checksums are listed in `docs/release/SHA256SUMS` (`sha256sum -c` passes).
- Two builds were byte-identical in G7 r2.
- The wheel built from `d2e0acc` for the Python qualification has the same SHA-256.
- The wheel and sdist were scanned: no keys and no host identity.

## Records and documents

| Item | Path |
|---|---|
| Final G7 record | `docs/release/final/g7_verification_1.0.0_2026-12-09_r2.txt` (first 1.0.0 run kept: `..._2026-12-09.txt`) |
| Quick start | `docs/release/final/quickstart_1.0.0_2026-12-09_r2.txt` |
| Python 3.12/3.13/3.14 | `docs/release/final/python_compat_1.0.0_2026-12-09_r2.txt` |
| Coverage | `docs/release/final/coverage_1.0.0_2026-12-09.txt` |
| Screenshots | `docs/release/final/screenshots/` (1.0.0); `docs/frontend/screenshots/` (rc1 redesign, before/after) |
| Representative evidence | `docs/release/evidence/` (6 bundles) |
| Release notes, changelog | `RELEASE_NOTES.md`, `CHANGELOG.md` |
| Acceptance | `FINAL_ACCEPTANCE_MATRIX.csv`, `RELEASE_ACCEPTANCE.md` §7 |
| Reports | `FINAL_1_0_0_ENGINEERING_REPORT.md`, `FINAL_TEST_SUMMARY.md`, `FINAL_COVERAGE_SUMMARY.md`, `FINAL_DEFECT_STATUS.md`, `FINAL_KNOWN_LIMITATIONS.md` |
| Review handovers | `FINAL_SECURITY_REVIEW_HANDOVER.md`, `FINAL_CODE_REVIEW_HANDOVER.md`, `docs/release/human_review/` |

**Note.** This file and the manifest were committed after the archive was built, because an archive cannot contain its own hash. Reviewers check the archive against the SHA-256 above, given to them by the owner.
