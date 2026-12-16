# LinuxForge 1.0.0: release identity verification

- **Date:** 2026-12-09.
- **Performed by:** Claude Code, the engineering agent. This is an engineering check, not a human review.
- **Frozen artifacts:** not modified. The review ZIP was not regenerated, and G7 was not repeated.

## 1. The commits

| Role | Commit | Tree |
|---|---|---|
| G7 r3 qualified implementation | `a4366b74f02d37440cf7b5a0e5e9abf8ee70050d` | `e1ead50732d8259a93b5562d5c0bcbf8dddc821f` |
| Independent review archive | `4b0f4a02d3e959ee43696042509e1316d0278e1d` | `48cf23eaec8916090424b20e4e710ff2710d99ad` |
| `main` = `day7/release`, before this document | `3a7a0f558328566be85f656cb4e1e19311e0f03d` | `9586acbbc1d5e959b9ac96f4b54ca57e628f8a2d` |

**History.** The history is linear: `a4366b7` → `8dd5cfe` → `4b0f4a0` → `3a7a0f5`. The commit that adds the seven release-preparation documents follows `3a7a0f5` and changes only those documents.

## 2. Every difference between the three commits

**`a4366b7` → `4b0f4a0`: 15 files, all documents or records.**
- G7 r3 and coverage r3 records;
- `docs/release/SHA256SUMS`, rewritten by G7 with the r3 wheel and sdist hashes;
- `docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md` (new);
- the FINAL_* summaries, `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv`, `docs/release/qualification/RELEASE_ACCEPTANCE.md`, `docs/release/release-notes.md`, `docs/history/development/PROGRESS_TRACKER.md` and `CLAUDE.md`;
- two files in `docs/release/human_review/`.

**`4b0f4a0` → `3a7a0f5`: 2 files.** `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` and `docs/release/final/review_archive_manifest.txt`. Both name the archive's hash, so they had to come after it.

**No qualification-relevant content differs.** The following command prints nothing for either range:

```bash
git diff --stat a4366b7 3a7a0f5 -- src tests scripts laboratories experiments pyproject.toml requirements.lock Makefile .github
```

None of the changed files is inside the sdist: the sdist's 204 entries were compared with the changed paths, with no overlap.

**Conclusion.** The current HEAD differs from the qualified implementation **only in documentation and release records**. No human decision is needed for identity.

## 3. Artifacts

| Check | Result |
|---|---|
| `sha256sum -c docs/release/SHA256SUMS` | wheel OK, sdist OK, SBOM OK |
| Wheel `dist/linuxforge-1.0.0-py3-none-any.whl` | `fa25afd0d02774cff491254ff7dc41c169f33e04f654bb06db7728814d71b83b` |
| sdist `dist/linuxforge-1.0.0.tar.gz` | `9d9feb05db1ccb3b479db2e79f3014f714ff735ae9e30ac62f2bf7126747c24e` |
| SBOM `docs/release/sbom.cdx.json` | `827a921f070f34f244c06aac14f0c58450b4f628c2340fc7046fc692d2ca426b` |
| Rebuild from a fresh clone of `3a7a0f5` (scratch directory, `python -m build`) | **Byte-identical** to both hashes above |

## 4. Review archive and handover kit (`dist/review/`, git-ignored)

| File | SHA-256 | Check |
|---|---|---|
| `LinuxForge_1.0.0_Independent_Review_Source.zip` | `af6f54534503d87d9f295b599605c68aeddb690a6dcd54f6d927b2dccf772467` | Matches `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md`, the manifest and the `.sha256` file |
| `…zip.sha256` | `a304f7925651afc3736be038e631d475a2dc73026c67f684b2801527a7402053` | OK |
| `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` (kit copy) | `14b5b44565e16b2cf8cb36b9d4ed8d4dad38624e1e8a3533acc8b4ea93b5ddcc` | Identical to the copy in `3a7a0f5` |
| `review_archive_manifest.txt` (kit copy) | `9f077e5b830b968d755b5bdc5647d0c2950737c7e78f00fcf28def15d85023ff` | Identical to the copy in `3a7a0f5` |
| `HANDOVER_SHA256SUMS` | `2de2686a030a155a9e50b281637ca69fe733ccb4145dd1cc6a700e2c1e327299` | `sha256sum -c`: all 4 OK |

The ZIP comment is `4b0f4a02d3e959ee43696042509e1316d0278e1d`. The tree reconstructed from the extracted ZIP was `48cf23ea…`, a check recorded when the archive was built.

## 5. To repeat these checks

```bash
git rev-parse a4366b7 a4366b7^{tree} 4b0f4a0 4b0f4a0^{tree} HEAD HEAD^{tree}
```

```bash
git diff --stat a4366b7 HEAD -- src tests scripts laboratories experiments pyproject.toml requirements.lock Makefile .github
```

```bash
sha256sum -c docs/release/SHA256SUMS
```

```bash
(cd dist/review && sha256sum -c HANDOVER_SHA256SUMS)
```

```bash
unzip -z dist/review/LinuxForge_1.0.0_Independent_Review_Source.zip
```
