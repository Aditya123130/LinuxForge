# LinuxForge 1.0.0: final release artifacts (local; not published)

Everything below was built on the release host. Nothing was uploaded, tagged or pushed.

## Source identity

| | |
|---|---|
| Version | 1.0.0 |
| Branch | `day7/release` (`main` is fast-forwarded locally to the same head) |
| Final qualified source (G7 r3, clean tree; after LF-REV-001..004) | `a4366b74f02d37440cf7b5a0e5e9abf8ee70050d` |
| **Review source commit** (the archive) | **`4b0f4a02d3e959ee43696042509e1316d0278e1d`** |
| Review source tree | **`48cf23eaec8916090424b20e4e710ff2710d99ad`** |
| Superseded review archive | Commit `ce6235a`, tree `44ae2e58…`, SHA-256 `0fecc24d…`. This is the archive the AI-assisted review examined. Do not use it for A11 or A18 |

**What changed between `a4366b7` and `4b0f4a0`:** documents only (the closure report, summaries, acceptance matrix, tracker). Product source and scripts are identical. To check:

```bash
git diff --stat a4366b7 4b0f4a0 -- src tests scripts laboratories experiments pyproject.toml requirements.lock Makefile
```

The expected output is empty.

## Independent review archive

| | |
|---|---|
| File | `dist/review/LinuxForge_1.0.0_Independent_Review_Source.zip` (git-ignored; hand it over out of band) |
| SHA-256 | **`af6f54534503d87d9f295b599605c68aeddb690a6dcd54f6d927b2dccf772467`** (also in `dist/review/…zip.sha256`) |
| Size | 14,429,301 bytes, 508 files, prefix `LinuxForge-1.0.0/` |
| Built by | `bash scripts/review_archive.sh 4b0f4a0 dist/review` (`git archive` of the commit). The ZIP comment is the full commit hash |
| Manifest | `docs/release/final/review_archive_manifest.txt` |
| Handover kit | `bash scripts/review_archive.sh --kit dist/review` adds this file, the manifest and `HANDOVER_SHA256SUMS` next to the ZIP (LF-REV-004) |

**Verification:**
- 508/508 files match the commit's blobs, with no extras.
- Two builds within the script and a second separate run were all byte-identical.
- Following `REVIEWER_INSTRUCTIONS.md` §1 on the extracted ZIP, `git add -A -f && git write-tree` reconstructs the tree `48cf23ea…`.
- No file from `review_inputs/` (the owner's AI-assisted review inputs) is in the archive.
- Scan: 0 private keys or tokens, 0 files naming this host's user, host or home path, and 0 excluded file kinds.
- From the extracted archive (fresh venv, `requirements.lock`):
  - 13 evidence bundles and campaigns verify;
  - its non-Docker tests: 1,131 passed, 28 skipped, 0 failed. Of the skips, 27 are ShellCheck tests (ShellCheck is not in the runtime lock) and 1 needs a git checkout.
- A planted fake key in a throwaway clone was detected again with this version of the script: the scan reported 1 file and the script exited 1.

**Excluded by construction (not tracked):**
- `.venv/`, `dist/`, caches;
- lab state and generated secrets;
- VM images;
- local evidence runs;
- the governing PDFs;
- untracked files.

**Kept, for the owner to decide:** the repository origin naming the owner's GitHub account, in `CONTRIBUTING.md`, `PHASE_0_FINAL_REPORT.md` and `docs/phase0/closure_verification_2026-12-08.txt`. Also the WSL NAT subnet and gateway in the Phase 0 probe records; the host's own addresses there are redacted. Removing them would make the archive differ from the commit.

## Package artifacts (built by G7 r3 from `a4366b7`)

| File | SHA-256 |
|---|---|
| `dist/linuxforge-1.0.0-py3-none-any.whl` | `fa25afd0d02774cff491254ff7dc41c169f33e04f654bb06db7728814d71b83b` |
| `dist/linuxforge-1.0.0.tar.gz` | `9d9feb05db1ccb3b479db2e79f3014f714ff735ae9e30ac62f2bf7126747c24e` |
| `docs/release/sbom.cdx.json` (CycloneDX 1.5, 15 runtime components) | `827a921f070f34f244c06aac14f0c58450b4f628c2340fc7046fc692d2ca426b` |

**Reproducibility:**
- Checksums are listed in `docs/release/SHA256SUMS` (`sha256sum -c` passes).
- Two builds were byte-identical in G7 r3.
- The wheel built from `9e6ebd5` for the Python qualification has the same SHA-256.
- The SBOM is unchanged: the review corrections did not change any dependency.
- Superseded artifacts from the first 1.0.0 source (`502a959`): wheel `b77e92c1…` and sdist `9b396d1e…`.

## Records and documents

| Item | Path |
|---|---|
| Final G7 record | `docs/release/final/g7_verification_1.0.0_2026-12-09_r3.txt` (r1 and r2 kept, superseded) |
| Quick start | `docs/release/final/quickstart_1.0.0_2026-12-09_r3.txt` |
| Python 3.12/3.13/3.14 | `docs/release/final/python_compat_1.0.0_2026-12-09_r3.txt` |
| Coverage | `docs/release/final/coverage_1.0.0_2026-12-09_r3.txt` |
| Review findings closure | `FINAL_REVIEW_FINDINGS_CLOSURE.md` (LF-REV-001..004) |
| Screenshots | `docs/release/final/screenshots/` (1.0.0); `docs/frontend/screenshots/` (rc1 redesign, before/after) |
| Representative evidence | `docs/release/evidence/` (6 bundles) |
| Release notes, changelog | `RELEASE_NOTES.md`, `CHANGELOG.md` |
| Acceptance | `FINAL_ACCEPTANCE_MATRIX.csv`, `RELEASE_ACCEPTANCE.md` §8 |
| Reports | `FINAL_1_0_0_ENGINEERING_REPORT.md`, `FINAL_TEST_SUMMARY.md`, `FINAL_COVERAGE_SUMMARY.md`, `FINAL_DEFECT_STATUS.md`, `FINAL_KNOWN_LIMITATIONS.md` |
| Review handovers | `FINAL_SECURITY_REVIEW_HANDOVER.md`, `FINAL_CODE_REVIEW_HANDOVER.md`, `docs/release/human_review/` |

**Note.** This file and the manifest were committed after the archive was built, because an archive cannot contain its own hash. They reach the reviewer as separate attachments in the handover kit (LF-REV-004). The reviewer checks the archive against the SHA-256 above, which the owner also gives through a second channel. The ZIP comment and the reconstructed tree identify the source without this file.
