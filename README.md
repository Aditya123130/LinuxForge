# LinuxForge 1.0.0

**Build. Break. Recover. Verify.** An educational Linux experimentation, controlled fault-injection, recovery-benchmarking and validation tool for the ETL403 Skill Lab – Linux course.

> **Status: version 1.0.0, qualified on the development host (release gate G7: 16 of 20 acceptance criteria PASS, 0 FAIL).** Still pending: an independent human security review and code review (A11, A18) and the student's academic deliverables (A19, A20). No `v1.0.0` release tag has been created yet.
>
> Everything below is stated with the project's status words:
> - **VERIFIED**: executed, with evidence.
> - **DEMONSTRATED**: a guided walk-through.
> - **DOCUMENTED**: a case study.
>
> Only VERIFIED counts as a result. Educational software: not production-ready and not a hardened sandbox.

## What it does (verified on the development host)

- **Experiments.** It runs declarative experiments. These are YAML files bound to a closed registry of 100 Python operations, with no arbitrary shell. There are three environments:
  - native, read-only host inspection plus an owned temporary workspace;
  - disposable, labelled rootless-Docker containers;
  - a disposable Rocky Linux VM for privileged topics (class C; not part of the verified set).
- **Faults.** It injects controlled faults into resources it owns, then detects, recovers and verifies. Confirmation, detection, restoration and cleanup are timed separately.
- **Benchmarks.** It runs benchmark campaigns: 3 warm-ups plus 30 measured trials, raw CSV, and an environment record.
- **Evidence.** It writes checksummed evidence bundles, each with an offline HTML report. `verify-evidence` detects any modification. This proves integrity, not authorship.
- **Syllabus.** It maps the ETL403 syllabus to experiments, scripts, guided demonstrations and case studies, each with an honest status.

| Item | Minimum | Verified here |
|---|---|---|
| Experiments | 30 | 36 of 60 planned |
| Bash lab scripts | 15 | 25 (plus 2 helpers), ShellCheck-clean and tested |
| Fault scenarios | 5 | 5 of 10 planned (FLT-01, 02, 06, 07, 10) |
| Benchmark campaigns | 3 | 7 of 8 planned |
| Automated tests | 70 | 1196 passed, 0 failed, 0 skipped on 1.0.0 (`make check`, including 37 rootless-Docker and 26 headless-browser tests); line coverage 95.80%, branch 90.45% |
| Backends | 2 | native and rootless Docker |

Sources: `linuxforge coverage`, the G7 record in `docs/release/final/`, `FINAL_TEST_SUMMARY.md` and `FINAL_COVERAGE_SUMMARY.md`.

## Architecture

```mermaid
flowchart LR
    Y["Experiment YAML<br/>(data only)"] --> V["Strict schema<br/>(Pydantic)"]
    V --> R["Closed operation registry<br/>(100 Python handlers)"]
    R --> L["Run lifecycle<br/>capability check → execute → assert<br/>→ fault/recover → cleanup"]
    L --> N["Native backend<br/>read-only host + owned workspace"]
    L --> D["Rootless Docker backend<br/>labelled containers, Compose lab"]
    L -. guided only .-> M["Disposable Rocky VM<br/>(class C)"]
    N & D --> X["Bounded executor<br/>argv only, timeouts, output caps"]
    L --> E["Evidence bundle<br/>JSON + CSV + report.html<br/>SHA256SUMS + manifest"]
```

Status precedence, worst wins: ERROR > TIMEOUT > FAIL > BLOCKED > SKIP > PASS. A failed recovery or an unverified cleanup can never be PASS. Details: [ARCHITECTURE.md](ARCHITECTURE.md).

## Experiment catalogue (36 implemented, all verified on the development host)

Classes: A is native on the host (read-only, or the owned workspace); B is a rootless container. Class C (VM-only) experiments are not implemented in 1.0. `linuxforge list` shows all 60 planned experiments with their honest state.

<details><summary>Show the 36 experiments and 5 fault scenarios</summary>

| ID | Class | Title |
|---|---|---|
| `EXP-001` | A | Linux distribution detection |
| `EXP-002` | A | Kernel and architecture inspection |
| `EXP-003` | A | Open-source package inventory |
| `EXP-004` | A | Environment variables |
| `EXP-005` | A | Directory structure |
| `EXP-006` | A | File lifecycle operations |
| `EXP-007` | A | Hard and symbolic links |
| `EXP-008` | A | File search and filtering |
| `EXP-009` | A | File permissions |
| `EXP-010` | A | File ownership |
| `EXP-011` | B | User and group lifecycle |
| `EXP-012` | B | Account locking |
| `EXP-013` | B | File ACLs |
| `EXP-014` | B | Default permissions / umask |
| `EXP-015` | A | Process creation and termination |
| `EXP-016` | A | Process priority |
| `EXP-017` | A | Foreground and background jobs |
| `EXP-018` | A | CPU and memory inspection |
| `EXP-019` | A | Device discovery |
| `EXP-020` | A | Disk usage |
| `EXP-028` | B | TCP/IP connectivity |
| `EXP-029` | B | DNS resolution |
| `EXP-033` | B | SSH connectivity |
| `EXP-034` | B | Apache HTTP |
| `EXP-035` | B | LAMP over HTTPS |
| `EXP-043` | A | Bash control structures |
| `EXP-044` | A | Bash arguments and variables |
| `EXP-045` | A | AWK processing |
| `EXP-046` | A | Scientific calculator |
| `EXP-047` | B | Cron scheduling |
| `EXP-048` | B | Backup and restore |
| `EXP-053` | B | Docker deployment and isolation |
| `EXP-054` | B | Docker resource limits |
| `EXP-058` | A | File integrity verification |
| `EXP-059` | A | System health reporting |
| `EXP-060` | A | Evidence generation and verification |

| Fault | Scenario |
|---|---|
| `FLT-01` | Stop the test web service; HTTPS health restored |
| `FLT-02` | Terminate an owned process; the replacement responds |
| `FLT-06` | Alter test permissions; expected access restored |
| `FLT-07` | Modify a test file; original checksum restored |
| `FLT-10` | Stop an owned container; service functional again |

</details>

## Verified benchmarks (this host only)

![Recovery downtime per fault campaign: median, P95 and min-max over 30 measured trials, log scale](docs/day7/benchmark_downtime.svg)

Each campaign ran 3 warm-ups and then 30 measured trials, and every campaign qualified. Raw CSV for every trial is in [`docs/day5/benchmarks/`](docs/day5/benchmarks/INDEX.md), and the chart is drawn from that data by `scripts/benchmark_chart.py`. Downtime is detection plus restoration, bounded by the probe poll interval. The figures describe one WSL2 host and are not extrapolated.

| Benchmark | Measure | Median | P95 | Min-max |
|---|---|---|---|---|
| BENCH-01 Execution overhead (EXP-001) | overhead | 67.7 ms | 92.5 ms | 62.1-101.3 ms |
| BENCH-02 Permission restoration (FLT-06) | downtime | 0.2 ms | 0.4 ms | 0.2-0.4 ms |
| BENCH-06 File restoration (FLT-07) | downtime | 12.6 ms | 15.3 ms | 7.8-15.4 ms |
| BENCH-03 Process recovery (FLT-02) | downtime | 51.6 ms | 52.4 ms | 51.2-52.4 ms |
| BENCH-05 Container recovery (FLT-10) | downtime | 506.6 ms | 748.4 ms | 392.5-811.9 ms |
| BENCH-04 Apache recovery (FLT-01) | downtime | 2170.7 ms | 2363.8 ms | 1953.0-2364.0 ms |
| BENCH-08 Report generation (EXP-001) | total | 1.14 ms | 1.34 ms | 1.00-1.35 ms |

## CI status

The GitHub Actions workflow (`.github/workflows/ci.yml`) runs lint, type checks, ShellCheck, the matrix check, the tests without Docker on Python 3.12-3.14, and a clean install. Hosted results are in the repository's **Actions** tab; hosted runners have no rootless Docker, so the Docker tests skip there by design. `make ci` runs the same steps locally.

The full local gate (`make check`, with rootless Docker and headless Chromium) passed 1196 of 1196 tests on 1.0.0; the record is in `docs/release/final/` and the per-criterion result in [FINAL_ACCEPTANCE_MATRIX.csv](FINAL_ACCEPTANCE_MATRIX.csv).

## Demo

`scripts/demo.sh` runs the live-demo sequence: doctor, filesystem and Bash suites, lab HTTPS and database, an owned web fault and a process fault, the HTML report, benchmarks, coverage, and lab down.
- Recorded transcript: `docs/day7/demo_rehearsal_2026-12-09.txt` (every step exited 0).
- Narrated 5-8 minute runbook: `docs/day7/DEMO_RUNBOOK.md`.

The transcript is a terminal recording, not a video.

## Supported platforms and prerequisites

LinuxForge was developed and verified on **one host**: Ubuntu 26.04 LTS under WSL2 (kernel 6.18), x86_64, with rootless Docker 29.1.3 and Docker Compose 2.40.3. **No claim is made that other Linux distributions work.** `linuxforge doctor` reports read-only what your host offers, and experiments whose requirements are missing are BLOCKED before anything runs.

| Need | For | Notes |
|---|---|---|
| Linux, x86_64, cgroup v2 | everything | Not tested on other architectures or on cgroup v1. |
| CPython >= 3.12 | the package | Qualified on 3.12.16, 3.13.18 and 3.14.4. |
| bash, coreutils, util-linux, procps, findutils, grep, tar, netcat | native (class A) experiments and Bash lab scripts | `doctor` checks the 17 programs used. |
| Rootless Docker, a `rootless` context, Compose v2 | container (class B) experiments and the lab | Rootful Docker and the `docker` group are deliberately not supported. |
| QEMU/KVM (optional) | the disposable Rocky Linux VM | Guided, class C; not needed for the verified set. |

LinuxForge refuses to run as root. It never uses sudo, never installs packages, and never changes host accounts, services, firewall, network, bootloader or disks.

## Quick start

From a clone of the repository:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e . --no-deps
```

```bash
.venv/bin/linuxforge doctor
```

```bash
.venv/bin/linuxforge list
```

```bash
.venv/bin/linuxforge run EXP-001
```

The run prints `evidence: <path>`, a new bundle under `./evidence/`. Verify it and render its report:

```bash
.venv/bin/linuxforge verify-evidence evidence/<run-id>
```

```bash
.venv/bin/linuxforge report evidence/<run-id> -o report.html
```

**Container experiments and the default lab** need rootless Docker. Build the lab images first, in the rootless daemon. They use digest-pinned Alpine bases and exact package versions; the base image and packages are downloaded once if they are not present:

```bash
make lab-images
```

```bash
.venv/bin/linuxforge lab up
```

```bash
.venv/bin/linuxforge run --suite day3
```

```bash
.venv/bin/linuxforge fault FLT-01
```

```bash
.venv/bin/linuxforge lab down
```

Other suites: `smoke`, `system`, `filesystem`, `bash`, `lab`, `day2`, `network`, `services`, `faults`, `day4`, `virtualization`. Benchmarks: `linuxforge benchmark --list`. Honest coverage on your host: `linuxforge coverage` (add `--html overview.html` for a static, offline overview page). Remove leftovers that LinuxForge owns: `linuxforge cleanup` (never prunes).

## Developer checks

```bash
make check
```

`make check` runs ruff, mypy --strict, ShellCheck, the matrix check and the full test suite, including the Docker tests when the rootless daemon is up.

```bash
make ci
```

`make ci` runs the steps of `.github/workflows/ci.yml` locally, without Docker or a VM, as on a hosted runner.

## Documents

| Document | Purpose |
|---|---|
| [SECURITY.md](SECURITY.md) | What LinuxForge protects and how; reporting a vulnerability |
| [LIMITATIONS.md](LIMITATIONS.md) | What it does not do, and what is not verified |
| [CHANGELOG.md](CHANGELOG.md) | Changes by campaign day |
| [RELEASE_NOTES.md](RELEASE_NOTES.md), [FINAL_ACCEPTANCE_MATRIX.csv](FINAL_ACCEPTANCE_MATRIX.csv) | 1.0.0 release notes and the A01-A20 acceptance status |
| [FINAL_REVIEW_FINDINGS_CLOSURE.md](FINAL_REVIEW_FINDINGS_CLOSURE.md) | Findings of a separate AI-assisted review and their corrections |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture and decisions |
| [SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md) | Authorization tiers, forbidden actions, stop conditions |
| [ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md) | Status definitions, gates G1–G7, release gates A01–A20 |
| [PROGRESS_TRACKER.md](PROGRESS_TRACKER.md) | Gate ledger and current state |
| [REQUIREMENTS_MATRIX.md](REQUIREMENTS_MATRIX.md) / [SYLLABUS_TRACEABILITY_MATRIX.md](SYLLABUS_TRACEABILITY_MATRIX.md) | 409 requirements and 190 syllabus topics, with honest statuses (generated) |
| [DAYS_01_TO_05_COMPREHENSIVE_AUDIT.md](DAYS_01_TO_05_COMPREHENSIVE_AUDIT.md), [SECURITY_ADVERSARIAL_TEST_REPORT.md](SECURITY_ADVERSARIAL_TEST_REPORT.md), [COVERAGE_IMPROVEMENT_REPORT.md](COVERAGE_IMPROVEMENT_REPORT.md), [POST_AUDIT_GATES.md](POST_AUDIT_GATES.md), [REQUIREMENTS_GAP_CLOSURE.md](REQUIREMENTS_GAP_CLOSURE.md), [DEFECT_CLOSURE_MATRIX.csv](DEFECT_CLOSURE_MATRIX.csv) | Retrospective hardening audit (internal self-review, not independent) |
| `DAY_0N_FINAL_REPORT.md`, `docs/dayN/`, `docs/hardening/` | Per-day reports and gate records |
| [docs/case_studies/](docs/case_studies/) | Case studies and guides (DOCUMENTED / DEMONSTRATED) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How the project was developed; reporting defects |

**Governing specifications.** The master development plan and the ETL403 syllabus PDF are kept locally and are intentionally **not** tracked in Git. Their SHA-256 checksums are in `docs/phase0/pdf_checksums.sha256`.

## AI assistance

Claude Code, an AI coding agent, was used extensively to develop, test and document LinuxForge, under the direction of the project owner, who set the scope and approved every privileged or outward-facing action. All engineering reviews were internal self-reviews; a separate AI-assisted source review found five issues, all corrected with regression tests ([FINAL_REVIEW_FINDINGS_CLOSURE.md](FINAL_REVIEW_FINDINGS_CLOSURE.md)). **No independent human review has taken place yet.**

## Academic context

LinuxForge is the ETL403 Skill Lab - Linux project. Its scope follows the course syllabus (units 1-6 and the practical list), mapped in [SYLLABUS_TRACEABILITY_MATRIX.md](SYLLABUS_TRACEABILITY_MATRIX.md). Every row there carries an honest status: verified, demonstrated, documented, or not covered.

## Scope and maintenance

LinuxForge is a completed, time-bounded educational engineering project. No active feature development, LTS or production support is planned. Source, documentation and available evidence remain under the Apache-2.0 licence. Supported claims refer to the verified release environment and date (2026-12-09). See [LIMITATIONS.md](LIMITATIONS.md).

## License

Apache License 2.0; see [LICENSE](LICENSE).
