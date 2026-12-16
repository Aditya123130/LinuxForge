# LinuxForge 1.0.0 maintenance validation

Executed 2026-12-09 UTC / 2026-12-10 Asia/Kolkata on Ubuntu 26.04.1 LTS, WSL2 x86_64. This is AI-assisted execution and source inspection, not independent human approval. A11/A18 remain CONDITION. A19/A20 are private academic deliverables and are not claimed complete.

## Source identities

| Identity | Commit / tree |
|---|---|
| Published main | `42ee58f39a3f4cd87966ecbcc8fba12534b7c62e` / `72693a08c0fdf979e64bfdcc17fd77910ca3f13d` |
| Existing draft PR #1 | `e348bba13cc47596406382b0c0a447ba1684bd1e` / `b716e701c831224a109e8841198a47562dcef55d` |
| Historical qualified implementation | `c0f1e99` (G7 r4) |
| Preserved historical human review archive | `46e7808d55b32814e848d6b9e9c6de3607e0b412` / `84bc84a65e7431ee79e7fe72f41a011ffc277ace` |
| New maintenance/package/review source | `370ca95d71c2f45b7efba8e945daa8d325a2ca36` / `8f0277a6a7d5dc620b1dbec2fce5dabfaf2e9696` |

The later record-only commit contains this report. It cannot contain its own hash. `src/`, `experiments/`, `laboratories/`, `scripts/bash_lab/`, `pyproject.toml`, `requirements.lock` and `Makefile` are unchanged from published main. The matrix generator and A19 release-helper behavior changed deliberately; do not describe all scripts as unchanged. Original gate transcripts, release manifests, screenshots and measured datasets retain their original bytes.

## Executed quality gates

| Check | Actual result |
|---|---|
| Baseline `make check` | 1196 passed, 0 failed, 0 skipped; 245.12 s |
| Changed-tree `PYTEST_ADDOPTS="--junitxml=/tmp/linuxforge-final-junit.xml" make check` | 1198 passed, 0 failed, 0 skipped; 277.97 s |
| Line / branch coverage | 5953/6214 = 95.80%; 1610/1780 = 90.45% |
| Ruff / format / strict mypy | Passed; 105 Python files formatted, 52 source files type-checked |
| ShellCheck / Bash syntax / environment-probe checks | Passed; 24 probe checks passed |
| Generated matrices / whitespace | Passed |
| Docker / Chromium tests in full suite | 37 Docker and 26 browser tests executed |
| Focused security/regression selection | 419 passed, 13.18 s |
| A19 helper tests | Initially 2 failed against the old script; after the scope change, 2 passed |
| `make ci` | Exit 0; 1161 passed, 37 deselected; 99.32 s; build/clean wheel install passed |
| Wheel non-Docker tests, each Python 3.12/3.13/3.14 | 1160 passed, 1 skipped (Git-only tracked-evidence check), 37 deselected; no failures |

The full suite emits one intentional `ssl.TLSVersion.TLSv1_1` deprecation warning from a negative TLS probe. No warnings were suppressed. The first wheel-test harness failed one provenance assertion because tests were run from a Git checkout against a correctly installed package with no Git identity. The corrected harness copies fixtures without `.git` or application source; no assertion or application code was weakened. Final package runtime members match the wheel tested by those full interpreter suites byte-for-byte.

## Installation, execution and A16

A fresh public GitHub clone of the cleanup branch established source access, correct remote and a clean starting tree. Fresh environments installed `requirements.lock`, then `pip install -e . --no-deps`. `Python 3.12.16, Python 3.13.18, Python 3.14.4` were independently exercised with wheel installs outside the source checkout. A separate Python 3.14 environment installed the sdist and ran EXP-001 and the packaged Bash experiment EXP-043. Dependency checks passed.

New native EXP-001 evidence passed seven assertions, verified cleanup and integrity checks. A modified copy was rejected (exit 1). The initial attempt to write evidence under `/mnt/c` returned an intentional protected-mount ERROR (exit 3); Linux-filesystem execution passed. This boundary was documented.

[A16.json](A16.json) records a clean clone of the local committed candidate, a fresh venv, the revised README SHA-256, exact commands and zero exit codes, including report generation, coverage HTML, image builds, the day3 suite, FLT-01 and verified lab teardown. This local clone validates the unpushed candidate; it does not claim the candidate is already available from GitHub.

## Lab, faults, reports and benchmarks

Preflight verified rootless daemon security options, context, resources, Linux disk space and no pre-existing containers. All five lab images built using the available cache. The real day3 suite passed DNS, SSH, HTTP/HTTPS, PHP and MariaDB checks. The real day4 suite passed FLT-01, FLT-02, FLT-06, FLT-07 and FLT-10. Generated evidence verified and lab teardown returned `verified: true`; final scans found zero containers and zero owned networks/volumes. No global prune or unrelated-resource deletion was used. A cold-cache network build was not tested.

Six original release bundles and seven original campaigns independently verified. All seven campaigns had three warm-ups and 30 measured trials; median/min/max/P95 were recalculated from raw CSVs. Historical data was not overwritten. A fresh short BENCH-06 (1+3) sanity run and a fresh BENCH-01 (3+30) campaign passed with verified evidence. Original timings remain historical host-specific measurements.

Fresh EXP-001 report and overview HTML were opened in Chromium at 360/1280 pixels with both color-scheme preferences: no overflow, page errors or external requests. Screenshots show actual output. Existing browser tests additionally exercise automatic accessibility and escaping/CSP checks. No WCAG certification or screen-reader testing is claimed.

The first lab-validation wrapper incorrectly passed the benchmark trials parent directory to `verify-evidence`; it was correctly rejected. That directory is not a bundle. The campaign and individual bundles verified, and the independent A16 lab rerun passed. This harness mistake was not an application defect.

## Packages and review archive

[PACKAGE_IDENTITY.json](PACKAGE_IDENTITY.json) records both final SHA-256 values and exact source identity. Two builds under `SOURCE_DATE_EPOCH=1700000000` were byte-identical. Wheel Python modules, YAML catalogue, Bash scripts and Compose asset were compared to source bytes; sdist contents were inspected. The wheel intentionally excludes Docker image build contexts; build lab images from the repository. No private academic material is included.

[SHA256SUMS](SHA256SUMS) applies to the current ignored `dist/` artifacts; historical `docs/release/SHA256SUMS` remains unchanged. [REVIEW_ARCHIVE.json](REVIEW_ARCHIVE.json) identifies the separately named new archive: 522 files match its Git commit, two archives were byte-identical, and no historical ZIP/hash was replaced.

## Documentation, review and remaining limits

The 16-page-file owner Wiki ZIP was extracted and every page read; all input hashes matched its manifest. Its 14 guide names, sidebar and footer were retained and merged with fresh verification and corrected source/asset details. 85 Wiki internal links resolve; all three referenced images returned valid responses. Current repository Markdown links have no missing local targets.

Wiki metadata says enabled, but the Git endpoint repeatedly returns `Repository not found` and all 15 Home/guide HTTP URLs redirect to the repository from this environment, even after the owner reported initialization. Therefore live Wiki clone/history and actual published page URLs remain unverified; proposed README Wiki links are explicitly marked pending. No Wiki content was pushed.

Existing PR #1 has no review comments. Its hosted CI run 48371251972 succeeded for `e348bba`; new local commits have no hosted CI result. No push, merge, tag or official release occurred. A11/A18 remain pending independent human reviewers. VM topics, physical hardware, other distributions/architectures and screen readers were not tested. No new blocking security defect was confirmed in the examined scope; this is not an exhaustive audit or vulnerability scan.

**Verdict: CONDITIONAL READY.** The software, package installs and local gates passed. Before merge, resolve Wiki access and review/publish its guides with owner approval, validate the live navigation, and run hosted CI for the proposed commit after an authorized push. Independent human review remains a release blocker. See [cleanup decisions](CLEANUP.md).
