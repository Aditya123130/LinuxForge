# LinuxForge 1.0.0: final test summary

All results below were obtained on the release host: Ubuntu 26.04 under WSL2, x86_64, rootless Docker 29.1.3, CPython 3.14.4 for the main runs.

**Source.**
- The final source is `502a959` (G7 r2).
- `d2e0acc` is the same code, two record-only commits earlier; the quick start and Python checks ran there.
- The first 1.0.0 qualification (G7 r1 on `d5980e6`) is kept as a record. FIN-DEF-003 superseded it.
- Historical rc1 results remain in `docs/day7/` and are not restated as 1.0.0 results.

## Automated tests

| Run | Source | Total | Passed | Failed | Skipped | Record |
|---|---|---|---|---|---|---|
| `make check` inside G7 r2: ruff, ruff format, mypy (52 files), ShellCheck and `bash -n` of every project script, matrix check, full pytest | `502a959` | 1,154 | 1,154 | 0 | 0 | `docs/release/final/g7_verification_1.0.0_2026-12-09_r2.txt` |
| Full pytest with coverage | `502a959` | 1,154 | 1,154 | 0 | 0 | `docs/release/final/coverage_1.0.0_2026-12-09.txt` |
| Installed wheel on CPython 3.12.16, 3.13.18 and 3.14.4 (non-Docker suite, per interpreter) | `d2e0acc` wheel (byte-identical to the G7 r2 wheel) | 1,117 | 1,096 | 0 | 21 (structural; see the record) | `docs/release/final/python_compat_1.0.0_2026-12-09_r2.txt` |
| First 1.0.0 G7 (`make check`) | `d5980e6` | 1,151 | 1,151 | 0 | 0 | `docs/release/final/g7_verification_1.0.0_2026-12-09.txt` |

**Composition.** Collected at `086ce87`; three regression tests (FIN-DEF-003) were added since, bringing the total to 1,154.

| Directory | Tests |
|---|---|
| unit | 400 |
| integration | 227 |
| security | 377 |
| CLI | 72 |
| regression | 15 |
| Docker | 37 |
| browser | 26 |

Markers overlap these directories. For example, 448 tests are marked `security`.

**The 26 browser tests.** They use Playwright with Chromium, run at 360, 768, 1280 and 1920 px, and include axe-core checks. All passed inside `make check`.
- Chromium is the only browser engine tested.
- Automated accessibility checks do not prove WCAG conformance.
- No screen reader was used.

## Functional checks (G7 r2, `502a959`)

**Experiments.** `run --all` gave 36 of 36 PASS, re-run on 1.0.0 into a fresh evidence root, with no residue. Catalogue: 36 of 60 implemented. The 24 optional targets are not implemented and not claimed.

**Bash lab scripts.** 27 files (25 numbered plus 2 helpers); 139 script tests passed.

**Fault scenarios.** 5 of 5 PASS (FLT-01, 02, 06, 07 and 10). Each was detected and recovered, with no empty REC fields. Timings in seconds:

| Scenario | Detection | Restoration |
|---|---|---|
| FLT-01 | 0.0013 | 2.0902 |
| FLT-10 | 0.0608 | 0.4291 |

**Docker lab.** Two down/up cycles from a clean state. Each cycle brought up 5 containers with the DB healthy and ports on 127.0.0.1 only.

**Resource limits.** EXP-054 passed 10 of 10 assertions.

**LAMP.** EXP-034 and EXP-035 are inside `run --all`. The 12 manual negative probes are recorded in `docs/release/human_review/SECURITY_TEST_EVIDENCE.md` §3. They were run on `086ce87`; the LAMP code is unchanged in 1.0.0.

**Benchmarks.** 7 qualifying campaigns (3 warm-ups and 30 measured trials each, with raw CSV, environment and summary). These are the tracked Day 5 campaigns, re-verified, not re-measured.

**Evidence.** 13 tracked bundles and campaigns verify, and a tampered copy is rejected. FIN-DEF-001 fixed the case of a fresh clone.

**Cleanup.** After G7: 0 containers, 0 networks, 0 volumes, 0 workspace directories.

**Quick start.** On a fresh clone of `d2e0acc` (version 1.0.0), all 12 README commands exited 0 (`docs/release/final/quickstart_1.0.0_2026-12-09_r2.txt`).

**Demo.** The scripted rehearsal passed (every step exit 0). A narrated rehearsal is still owed by the presenter (A20).

**Builds.** Two builds of the wheel and sdist were byte-identical. They installed on 3.12 and 3.14, and the sdist installed too.
