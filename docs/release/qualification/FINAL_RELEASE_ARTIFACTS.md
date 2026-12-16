# LinuxForge 1.0.0: final release artifacts

> **Historical record.** This page describes the build qualified on 2026-12-09, before the release. The published files and their checksums are on the [1.0.0 release page](https://github.com/Aditya123130/LinuxForge/releases/tag/v1.0.0) and in [SHA256SUMS](../SHA256SUMS).

> Historical qualification/archive identities below are preserved. Current documentation maintenance has a separate [validation and artifact record](../../history/pr1/README.md); do not apply an old package or archive hash to the changed tree.

Built on the release host. The packages are not uploaded to any package index. No `v1.0.0` tag or GitHub release exists yet.

## Source identity

| | |
|---|---|
| Version | 1.0.0 |
| Final qualification (G7 r4, clean tree) | `c0f1e99` |
| **Final source commit** (review archive; packages built from `bde7860`, which has the same tree contents for every packaged file) | **`46e7808d55b32814e848d6b9e9c6de3607e0b412`** |
| Final source tree | **`84bc84a65e7431ee79e7fe72f41a011ffc277ace`** |
| Superseded review archives | `4b0f4a0` (`af6f5453…`) and `ce6235a` (`0fecc24d…`). Do not use them for A11 or A18 |

**What changed between `c0f1e99` and `46e7808`:**
- `CHANGELOG.md` and `docs/release/release-notes.md` status lines;
- `.gitattributes` whitespace exemptions for verbatim records;
- one trailing space in `docs/design-system.md`;
- an extra blank line at the end of `docs/release/qualification/RELEASE_ACCEPTANCE.md`;
- records.

No code, test, dependency or configuration change. Re-checked on `bde7860` with `make ci`: 1159 passed.

```bash
git diff --stat c0f1e99 46e7808 -- src tests scripts laboratories experiments pyproject.toml requirements.lock Makefile .github
```

Expected: no output.

## Packages (`docs/release/SHA256SUMS`)

| File | SHA-256 |
|---|---|
| `dist/linuxforge-1.0.0-py3-none-any.whl` | `241dcb4b70825c23aae041c41205a629959278c0fb95389ca87a3de6cd760701` (identical to G7 r4) |
| `dist/linuxforge-1.0.0.tar.gz` | `5b3e43384461bb389dbd15ee37d288b52bac714ac4b9266a4c92319618ab4850` (G7 r4 built `db9b627d…`; it differs only by the `CHANGELOG.md` line) |
| `docs/release/sbom.cdx.json` (CycloneDX 1.5, 15 runtime components; regenerated, unchanged) | `827a921f070f34f244c06aac14f0c58450b4f628c2340fc7046fc692d2ca426b` |

**Verification:**
- Two builds were byte-identical.
- The sdist was installed into a fresh venv: `linuxforge 1.0.0`.
- Wheel installation on 3.12 and 3.14 was checked in G7 r4.
- The sdist contains only `src`, `experiments`, `scripts/bash_lab`, `laboratories`, `tests` and the listed root files. It contains no PDFs, review inputs, evidence runs, keys or caches.

## Independent review archive (`dist/review/`, git-ignored)

| | |
|---|---|
| File | `LinuxForge_1.0.0_Independent_Review_Source.zip` |
| SHA-256 | **`eca590ac0464c4f5dc6adb3d7e2bd8b194f51cf6d30abb65e1d299aac1a5e1b8`** |
| Size | 14,459,886 bytes, 518 files |
| ZIP comment | `46e7808d55b32814e848d6b9e9c6de3607e0b412` |
| Manifest | `docs/release/final/review_archive_manifest.txt` |
| Handover kit | `bash scripts/review_archive.sh --kit dist/review` |

**Verification:**
- 518/518 files match the commit, with no extras.
- Two builds were byte-identical.
- Scan: 0 keys or tokens, 0 identity hits, 0 excluded kinds.
- The review inputs are not included.

## Records

| Record | Path |
|---|---|
| G7 r4 (final) | `docs/release/final/g7_verification_1.0.0_2026-12-09_r4.txt` |
| Coverage r4 | `docs/release/final/coverage_1.0.0_2026-12-09_r4.txt` |
| Quick start r4 (README `d17a21eb`) | `docs/release/final/quickstart_1.0.0_2026-12-09_r4.txt` |
| Python 3.12/3.13/3.14 (same code, `9e6ebd5`) | `docs/release/final/python_compat_1.0.0_2026-12-09_r3.txt` |
| Acceptance | `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv` |
| Review findings | `docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md` (LF-REV-001..005) |

This file and the manifest were committed after the archive was built, because an archive cannot contain its own hash.
