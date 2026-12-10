# LinuxForge 1.0: coverage improvement report (Days 1-5 retrospective)

- **Date:** 2026-12-09.
- **Tool:** coverage.py 7.18.0 with `branch = true` (source `linuxforge`), on CPython 3.14.4.
- **Line and branch coverage are reported separately.** coverage.py's own "Cover" column combines the two, so it is never quoted here. Summaries come from `scripts/coverage_summary.py`.
- **Tracked summaries:** `docs/hardening/coverage_2026-12-09.json`, which includes the SHA-256 of each full JSON report.
- **Full reports** stay local: `evidence/coverage/`, git-ignored, because the pytest logs contain the home path.

## 1. Result against the targets

| Target (hardening instruction) | Required | Measured on `ab2bd65` (source identical to `db79a8d`) | Met |
|---|---|---|---|
| Overall line coverage | >= 92% | **5541 / 5778 = 95.90%** | yes |
| Overall branch coverage | >= 85% | **1470 / 1632 = 90.07%** | yes |
| Safety, validation, subprocess, cleanup/ownership, evidence-verification and recovery modules (11 modules, listed in `scripts/coverage_summary.py`) | >= 95% line each | lowest: `core/executor.py` **95.9%** line (91.2% branch); 4 of the 11 are at 100% line | yes |

- **Run:** 1102 passed, 0 failed, 0 skipped. There was 1 warning: the deprecation of `ssl.TLSVersion.TLSv1_1`, which the Docker lab test uses deliberately to show that TLS 1.1 is refused.
- **No artificial exclusions.**
  - The three `# pragma: no cover` lines in `src/` (`core/executor.py`, `core/history.py`, `core/lifecycle.py`) existed before the audit and are unchanged. They exclude 18 lines at both the baseline and the final measurement.
  - The coverage configuration has no `omit` and no `exclude_lines`.

## 2. Baseline, and an honest caveat

There are two baseline measurements of `a864e59`, the commit that started the audit:

| Measurement | When / how | Lines | Branches |
|---|---|---|---|
| Recorded at audit start (`docs/history/development/DAYS_01_TO_05_COMPREHENSIVE_AUDIT.md`) | 2026-12-08 12:59 UTC, in the repository 12 s after `a864e59` was committed; full suite, 733 passed; overlapped edits to three source files | 5048 / 5638 = **89.54%** | 1236 / 1588 = **77.83%** |
| Re-measured for this report | 2026-12-09 01:13 UTC, in a temporary `git worktree` of `a864e59` with the project venv (`PYTHONPATH` pointed at the worktree source, confirmed by the per-file statement counts); 706 passed, 27 skipped | 5084 / 5613 = **90.58%** | 1260 / 1584 = **79.55%** |

- **Why re-measure.** The per-module JSON of the first measurement was lost when WSL restarted at 2026-12-09 00:18. The re-measurement exists to give a like-for-like per-module comparison.
- **Why 27 were skipped.** The 27 skipped cases are the parametrized ShellCheck tests. They look for `.venv/bin/shellcheck` relative to the checkout, and the worktree had no `.venv`. They exercise ShellCheck, not `linuxforge` code.
- **Cause of the difference.** The two baselines differ by 25 statements and 4 branches, over the same 50 files. The audit document records why: the first run overlapped edits to `core/capabilities.py`, `operations/lab_services.py` and `operations/inspect.py` (the start of the CORE-004 and NET-001/002 work), so it did not measure `a864e59` exactly. The worktree re-measurement is therefore the clean baseline, and the per-module table uses it. The improvement is still stated against both:
  - Lines: +6.36 points against the recorded baseline, +5.32 against the re-measured one.
  - Branches: +12.24 points against the recorded baseline, +10.52 against the re-measured one.

## 3. Per-module coverage (re-measured baseline `a864e59` → final `ab2bd65`)

| Module | Critical | Line before | Line after | Branch before | Branch after | Missed lines / branches now |
|---|---|---|---|---|---|---|
| `__init__.py` |  | 100.0% | 100.0% | 100.0% | 100.0% | 0 / 0 |
| `__main__.py` |  | 0.0% | 0.0% | 0.0% | 0.0% | 3 / 2 |
| `backends/docker.py` | yes | 93.0% | 100.0% | 78.6% | 98.2% | 0 / 1 |
| `backends/native.py` |  | 83.3% | 83.3% | 50.0% | 50.0% | 2 / 2 |
| `benchmarking/campaign.py` |  | 95.2% | 95.2% | 87.5% | 87.5% | 11 / 7 |
| `cli.py` |  | 71.7% | 99.4% | 69.4% | 99.0% | 3 / 2 |
| `core/assertions.py` |  | 96.6% | 96.6% | 93.5% | 93.5% | 3 / 3 |
| `core/capabilities.py` |  | 84.9% | 86.0% | 61.9% | 61.9% | 31 / 16 |
| `core/catalogue.py` |  | 90.2% | 90.2% | 85.7% | 85.7% | 12 / 6 |
| `core/context.py` |  | 91.0% | 91.0% | 78.6% | 78.6% | 6 / 3 |
| `core/errors.py` |  | 100.0% | 100.0% | 100.0% | 100.0% | 0 / 0 |
| `core/executor.py` | yes | 86.4% | 95.9% | 76.2% | 91.2% | 9 / 7 |
| `core/history.py` |  | 87.9% | 87.9% | 76.9% | 76.9% | 12 / 6 |
| `core/lifecycle.py` |  | 95.7% | 95.7% | 88.0% | 88.0% | 15 / 11 |
| `core/recovery.py` | yes | 94.8% | 100.0% | 84.2% | 100.0% | 0 / 0 |
| `core/registry.py` | yes | 98.8% | 98.8% | 95.8% | 95.8% | 1 / 1 |
| `core/schema.py` | yes | 92.9% | 99.6% | 83.3% | 99.0% | 1 / 1 |
| `core/status.py` |  | 100.0% | 100.0% | 100.0% | 100.0% | 0 / 0 |
| `core/suites.py` |  | 92.2% | 92.2% | 79.4% | 79.4% | 8 / 7 |
| `core/workspace.py` | yes | 90.0% | 98.5% | 77.5% | 96.9% | 6 / 4 |
| `core/yamlsafe.py` | yes | 97.0% | 97.0% | 93.8% | 93.8% | 2 / 2 |
| `evidence/coverage.py` |  | 94.7% | 94.7% | 92.9% | 92.9% | 2 / 1 |
| `evidence/index.py` |  | 92.0% | 91.8% | 93.8% | 93.8% | 4 / 1 |
| `evidence/provenance.py` |  | 83.3% | 83.3% | 75.0% | 75.0% | 5 / 1 |
| `evidence/report.py` |  | 97.8% | 97.8% | 87.5% | 87.5% | 2 / 3 |
| `evidence/verify.py` | yes | 83.5% | 100.0% | 78.0% | 100.0% | 0 / 0 |
| `evidence/writer.py` | yes | 82.8% | 98.9% | 63.6% | 95.8% | 1 / 1 |
| `lab/clients.py` |  | 98.7% | 98.7% | 91.7% | 91.7% | 1 / 1 |
| `lab/environment.py` |  | 88.5% | 88.5% | 69.4% | 69.4% | 23 / 19 |
| `lab/pki.py` |  | 95.2% | 95.2% | 83.3% | 83.3% | 2 / 1 |
| `lab/plan.py` |  | 98.6% | 98.6% | 94.4% | 94.4% | 1 / 1 |
| `operations/__init__.py` |  | 100.0% | 100.0% | 100.0% | 100.0% | 0 / 0 |
| `operations/bash_lab.py` |  | 97.1% | 97.5% | 83.3% | 90.0% | 2 / 2 |
| `operations/container.py` |  | 96.0% | 96.0% | 79.2% | 79.2% | 8 / 5 |
| `operations/faults.py` |  | 95.6% | 95.6% | 80.4% | 80.4% | 10 / 9 |
| `operations/files.py` |  | 86.3% | 95.7% | 40.0% | 75.0% | 11 / 5 |
| `operations/inspect.py` |  | 96.7% | 96.2% | 81.2% | 81.0% | 7 / 8 |
| `operations/lab_services.py` |  | 97.0% | 96.7% | 83.3% | 82.4% | 7 / 6 |
| `operations/process.py` |  | 95.6% | 95.6% | 80.0% | 80.0% | 5 / 4 |
| `operations/system.py` |  | 92.9% | 92.9% | 94.4% | 94.4% | 8 / 2 |
| `operations/virtualization.py` |  | 90.1% | 90.1% | 59.1% | 59.1% | 11 / 9 |
| `operations/workspace.py` |  | 98.1% | 98.1% | 50.0% | 50.0% | 1 / 1 |
| `safety/guards.py` | yes | 87.9% | 100.0% | 79.2% | 100.0% | 0 / 0 |
| `safety/storage.py` | yes | 98.7% | 98.7% | 97.6% | 97.6% | 1 / 1 |

## 4. What raised the figures

Coverage was raised by tests of behaviour that matters, not by calling code for its own sake. The audit work that produced these tests also found real defects; the defect IDs below say which. Each was fixed with its own regression test:
- **Evidence verifier** (`tests/security/test_evidence_verify_paths.py`, 34 cases): every rejection path, including symlinks, special files, duplicate JSON keys, deep nesting, manifest/record disagreement and campaign bundles, plus the writer's refusals and the discarding of partial bundles. Related defects: HRD-008..011.
- **Executor and workspace:** process-group kill escalation, output caps, `O_NOFOLLOW` and `O_NONBLOCK` opens, stale-workspace ownership. Related defects: HRD-001..007.
- **Recovery engine** (`tests/integration/test_recovery_engine.py`): injection errors, a lying probe, data-changing recovery, deadline TIMEOUTs, overruns, verify errors, repeated runs, and the invalid-definition corpus.
- **Schema, guards and the Docker backend:** assertion specifications, operation-maximum timeouts, probe references, cleanup requirements; refusal of unlabelled containers by the Docker backend (scripted executor, no daemon).
- **CLI** (`tests/cli/test_cli_paths.py`, 23 cases): lab, cleanup, benchmark, suite, history and report paths with fakes, root refusal, Ctrl-C. Related defect: HRD-025 (terminal-output injection).
- **Archive operations** (`tests/integration/test_workspace_tar.py`): found HRD-028. `ws_tar_extract` could never succeed, because no experiment had ever run it.

## 5. Modules still below 95% line, and why

None of these is in the critical set. They are listed so that the overall figure does not hide them.

| Module | Line | Uncovered behaviour | Why not covered |
|---|---|---|---|
| `__main__.py` | 0% (3 lines) | `python -m linuxforge` | The tests use the console script and `cli.main`; the module is a two-line delegation. |
| `backends/native.py` | 83.3% (2 lines) | Error branches of a thin wrapper | Low value. |
| `evidence/provenance.py` | 83.3% (5 lines) | Git unavailable or failing when provenance is recorded | Needs a broken `git`; left uncovered. |
| `core/capabilities.py` | 86.0% | Detection branches for hosts unlike this one (no systemd, no apt, other package managers, missing cgroup controllers) | They only run on other hosts. Faking every host shape would test the fakes. |
| `core/history.py` | 87.9% | SQLite failure paths (locked or corrupt database) | Partly covered; corrupting the database safely needs more fixtures. |
| `lab/environment.py` | 88.5% | Compose failure branches (daemon errors mid-`up`, partial teardown) | The happy paths and refusals run against the real rootless daemon. Forcing daemon failures would mean breaking the daemon. |
| `operations/virtualization.py` | 90.1% | Error branches for missing cgroup files in EXP-053/054 | These only occur on hosts without those controllers. |
| `core/catalogue.py`, `core/context.py`, `core/suites.py`, `operations/system.py` | 90-93% | Minor error branches | Lower priority than the safety modules. |

## 6. Limits of this measurement

- **One host.** Coverage comes from one host and one Python (3.14.4). The compatibility runs on 3.12 and 3.13 (`scripts/python_compat.sh`) are not part of this figure.
- **Docker tests.** The 37 Docker tests ran against the real rootless daemon. On hosted CI, which has never been run, they would skip, and coverage there would be lower.
- **Coverage is not correctness.** It shows which lines ran, not that they are right. Correctness evidence is in the tests' assertions, the requalified gates (`POST_AUDIT_GATES.md`) and the defect register (`DEFECT_CLOSURE_MATRIX.csv`).
