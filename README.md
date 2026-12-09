# LinuxForge 1.0

**Build. Break. Recover. Verify.** An educational Linux experimentation, controlled fault-injection, recovery-benchmarking and validation tool for the ETL403 Skill Lab – Linux course.

> **Status: 1.0 release candidate. Not yet released or published; owner release approval pending.**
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
| Automated tests | 70 | 1102 collected, 1102 passed; line coverage 95.90%, branch 90.07% |
| Backends | 2 | native and rootless Docker |

The sources for this table:
- `linuxforge coverage`;
- `POST_AUDIT_GATES.md`;
- `COVERAGE_IMPROVEMENT_REPORT.md`.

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

Other suites: `smoke`, `system`, `filesystem`, `bash`, `lab`, `day2`, `network`, `services`, `faults`, `day4`, `virtualization`. Benchmarks: `linuxforge benchmark --list`. Honest coverage on your host: `linuxforge coverage`. Remove leftovers that LinuxForge owns: `linuxforge cleanup` (never prunes).

## Developer checks

```bash
make check
```

`make check` runs ruff, mypy --strict, ShellCheck, the matrix check and the full test suite, including the Docker tests when the rootless daemon is up.

```bash
make ci
```

`make ci` runs the steps of `.github/workflows/ci.yml` locally, without Docker or a VM, as on a hosted runner. That workflow has **never run on GitHub**, because push is not approved.

## Documents

| Document | Purpose |
|---|---|
| [SECURITY.md](SECURITY.md) | What LinuxForge protects and how; reporting a vulnerability |
| [LIMITATIONS.md](LIMITATIONS.md) | What it does not do, and what is not verified |
| [CHANGELOG.md](CHANGELOG.md) | Changes by campaign day |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture and decisions |
| [SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md) | Authorization tiers, forbidden actions, stop conditions |
| [ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md) | Status definitions, gates G1–G7, release gates A01–A20 |
| [PROGRESS_TRACKER.md](PROGRESS_TRACKER.md) | Gate ledger and current state |
| [REQUIREMENTS_MATRIX.md](REQUIREMENTS_MATRIX.md) / [SYLLABUS_TRACEABILITY_MATRIX.md](SYLLABUS_TRACEABILITY_MATRIX.md) | 409 requirements and 190 syllabus topics, with honest statuses (generated) |
| [DAYS_01_TO_05_COMPREHENSIVE_AUDIT.md](DAYS_01_TO_05_COMPREHENSIVE_AUDIT.md), [SECURITY_ADVERSARIAL_TEST_REPORT.md](SECURITY_ADVERSARIAL_TEST_REPORT.md), [COVERAGE_IMPROVEMENT_REPORT.md](COVERAGE_IMPROVEMENT_REPORT.md), [POST_AUDIT_GATES.md](POST_AUDIT_GATES.md), [REQUIREMENTS_GAP_CLOSURE.md](REQUIREMENTS_GAP_CLOSURE.md), [DEFECT_CLOSURE_MATRIX.csv](DEFECT_CLOSURE_MATRIX.csv) | Retrospective hardening audit (internal self-review, not independent) |
| `DAY_0N_FINAL_REPORT.md`, `docs/dayN/`, `docs/hardening/` | Per-day reports and gate records |
| [docs/case_studies/](docs/case_studies/) | Case studies and guides (DOCUMENTED / DEMONSTRATED) |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Version control and agent ownership |

**Governing specifications.** The master development plan and the ETL403 syllabus PDF are kept locally and are intentionally **not** tracked in Git. Their SHA-256 checksums are in `docs/phase0/pdf_checksums.sha256`.

## Scope and maintenance

LinuxForge is a completed, time-bounded educational project. No feature roadmap, LTS or support is planned. See [LIMITATIONS.md](LIMITATIONS.md).

## License

Apache License 2.0; see [LICENSE](LICENSE).
