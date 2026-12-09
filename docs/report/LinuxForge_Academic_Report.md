# LinuxForge 1.0

## Build. Break. Recover. Verify.

### A reproducible Linux experimentation, controlled fault-injection, recovery-benchmarking and validation tool

**Project report: ETL403 Skill Lab – Linux**

| | |
|---|---|
| Student | [name, roll number: to be completed by the student] |
| Programme / semester | [to be completed] |
| Institution / department | [to be completed] |
| Guide | [to be completed] |
| Academic year | [to be completed] |
| Software version | LinuxForge 1.0.0 release candidate (`1.0.0rc1`), 2026-12-09 |

---

### Certificate

[The institution's certificate page goes here, signed by the guide and the head of department. It is left blank on purpose: this report does not reproduce or invent any signature, name or approval.]

---

### Declaration of authorship and AI assistance

LinuxForge was planned, implemented, tested and documented in a seven-day engineering campaign, directed and approved by the student. **All engineering work (code, tests, scripts and documents) was performed by Claude Code, an AI coding agent, under the student's instructions.** The student set the scope, made the approval decisions recorded in `PROGRESS_TRACKER.md` (A1-A10), and controlled every privileged or outward-facing action. Two further points follow from this:
- All reviews in this project were internal self-reviews by the same agent. No independent review took place (§9.4).
- Every number in this report comes from an executed command whose record is in the repository. Nothing is estimated or invented.

The student should adapt this declaration to the institution's academic-integrity policy before submission.

### Acknowledgements

[To be written by the student.]

---

## Abstract

Linux laboratory courses teach administration by doing: creating users, changing permissions, configuring services, breaking them and repairing them. Doing this on a personal computer is risky, and students rarely get evidence that what they did actually worked.

LinuxForge is a command-line tool that turns these exercises into **declarative, repeatable experiments** with **checksummed evidence**. An experiment is a YAML file. Its steps bind to a closed registry of 100 typed Python operations, so no YAML file can run an arbitrary shell command. Experiments run in three environments:
- read-only on the host, or inside a private owned workspace;
- in disposable, labelled, rootless Docker containers, including a multi-service lab (DNS, SSH, Apache, a LAMP application over HTTPS with a local certificate authority);
- in a disposable virtual machine for topics that need real privileges (guided only in this release).

A **fault and recovery engine** injects controlled faults into resources that LinuxForge itself owns. It detects each fault, restores service and verifies the result, timing confirmation, detection, restoration and cleanup separately. A **benchmark engine** runs 3 warm-ups and 30 measured trials per campaign and keeps the raw data.

On the development host (Ubuntu 26.04 under WSL2, rootless Docker), version 1.0 verifies:
- 36 of 60 planned experiments, 5 of 10 fault scenarios and 7 of 8 benchmark campaigns;
- 25 numbered Bash lab scripts.

All 1103 automated tests pass on the release candidate, with 95.90% line and 90.07% branch coverage (measured after the audit). A retrospective adversarial audit of the first five days found 28 defects, none critical or high; all were fixed with regression tests. Measured recovery downtime ranges from a median of 0.2 ms (restoring file permissions) to 2170.7 ms (restarting the HTTPS web service). The limitations are stated explicitly:
- one host only;
- no hosted CI run;
- no independent review;
- the destructive storage, SELinux and firewall laboratories left to a virtual machine.

**Keywords:** Linux administration, fault injection, recovery measurement, containers, evidence integrity, education.

---

## Contents

1. Introduction: problem and objectives
2. Background
3. Requirements, scope and safety boundaries
4. Architecture
5. Implementation
6. Fault injection and recovery
7. Testing, security audit and measured results
8. Syllabus mapping
9. Limitations
10. Conclusion
11. References

Appendix A: commands and records. Appendix B: glossary.

---

## 1. Introduction: problem and objectives

### 1.1 Problem

The ETL403 Skill Lab – Linux syllabus covers:
- open-source software;
- installation and architecture;
- networks and servers (DNS, DHCP, SSH, Apache, LAMP, file sharing);
- Bash scripting;
- security and virtualization;
- advanced operating systems (IoT and cloud);
- thirteen practical categories, from Linux commands to Docker and cloud case studies.

Three problems recur when students do these practicals on their own machines:

1. **Risk.** Practicals such as partitioning, user management, firewall changes and service configuration change the machine. A mistake on a personal laptop can destroy data or lock the student out. Many students therefore skip the "break it" half of the exercise.
2. **No evidence.** A practical is usually "done" when the screen looks right. There is no record of the exact commands and outputs, of what was checked, or of whether the system was left clean. Results cannot be re-checked later.
3. **No measurement.** "The service came back" is not the same as "the service came back in 2.2 s, and here are the 30 measurements". Recovery behaviour is rarely measured, and when it is, warm-up effects, failed trials and noise are often ignored.

### 1.2 Objectives

The master development plan (MDP) for LinuxForge 1.0 set these objectives. Each is measured in this report:

| # | Objective | Minimum | Achieved (verified) |
|---|---|---|---|
| O1 | Run syllabus experiments safely and reproducibly | 30 verified experiments | **36** (of 60 planned) |
| O2 | Teach Bash through tested scripts | 15 scripts | **25** numbered scripts (+2 helpers) |
| O3 | Inject and recover from controlled faults | 5 verified scenarios | **5** (of 10 planned) |
| O4 | Measure recovery rigorously | 3 benchmark campaigns | **7** qualifying campaigns |
| O5 | Produce verifiable evidence for every run | all runs | every bundle checksummed; `verify-evidence` |
| O6 | Be honest about coverage | statuses for every syllabus topic | 190 syllabus rows, each with a status |
| O7 | Be tested | 70 meaningful tests | **1103** tests passing |
| O8 | Never harm the host | zero host changes | enforced by design and tests (§3, §7) |

### 1.3 Approach and timeline

The project ran as a fixed seven-day campaign. Each day ended in an acceptance gate (G1 to G7) that had to pass before the next day began:

| Phase | Date | Content | Gate |
|---|---|---|---|
| Phase 0 | 2026-12-06 | Requirements (409), syllabus traceability (190 rows), architecture review, safety boundaries, environment probe | owner acceptance |
| Day 1 | 2026-12-08 | Package, CLI, schema, registry, safe executor, lifecycle, evidence, native and Docker backends, EXP-001/002/009 | G1 PASS |
| Day 2 | 2026-12-08 | System, file, process and user experiments; Bash scripts; history; suites; storage guard | G2 PASS |
| Day 3 | 2026-12-08 | Compose lab: DNS, SSH, Apache, LAMP over HTTPS, local CA | G3 PASS |
| Day 4 | 2026-12-08 | Fault and recovery engines, five fault scenarios | G4 PASS |
| Day 5 | 2026-12-08 | Benchmarks, HTML report, coverage command, container isolation and limits, case studies, feature freeze | G5 PASS |
| Audit | 2026-12-08/09 | Retrospective adversarial audit of Days 1-5, coverage expansion, G1-G5 requalification | G1-G5 PASS again |
| Day 6 | 2026-12-09 | CI steps run locally, clean installs on Python 3.12-3.14, security and limitations documents | G6 PASS |
| Day 7 | 2026-12-09 | Release package, this report, presentation, demo, acceptance evaluation | G7 (release decision) |

The campaign days were engineering days, not calendar days: Days 1-5 were executed on one calendar date. The whole development history is in the local Git repository (`git log`). Nothing has been pushed or published, because publication needs separate approval from the student.

---

## 2. Background

### 2.1 Linux administration topics

Linux exposes most of its state as files: `/proc` and `/sys` for processes, kernel and devices, and `/etc` for configuration. Most administration therefore reduces to reading files, running small programs and checking their output. LinuxForge relies on this. Nearly all its host inspection reads files directly, or runs one of 17 small, allowlisted programs such as `uname`, `id`, `ps`, `df` and `stat`, with fixed arguments.

Permissions (owner/group/other bits, umask, ACLs), users and groups, processes and signals, and services are the core of the syllabus's "Linux commands" and "process management" practicals. Networking topics need servers to talk to (DNS, SSH, HTTP/HTTPS, a database). Security topics (SELinux, firewalls, encryption) and storage topics (partitions, LVM, RAID) need real privileges.

### 2.2 Containers and namespaces

A container is a group of processes with private **namespaces** (process IDs, mounts, network, hostname, IPC, users) and **cgroup** resource limits (memory, CPU, number of processes). Docker drives these kernel features.

By default the Docker daemon runs as root, so access to it is equivalent to root access on the host. **Rootless Docker** runs the daemon inside an unprivileged user namespace: a container "root" is mapped to the ordinary user, and escaping the container yields only that user's rights. LinuxForge uses rootless Docker only (owner decision PCR-04). Every container is also given:
- `--cap-drop ALL`, with only named capabilities added back;
- `no-new-privileges`;
- memory and process-count limits;
- no host mounts and no host networking.

### 2.3 Fault injection and recovery

Fault injection deliberately breaks a system to check that it is detected and repaired. The practice is known from "chaos engineering" in large distributed systems [5].

LinuxForge applies a strictly bounded version. Faults are injected only into resources LinuxForge created and labelled. Each fault has a defined detection probe, a restoration action and a verification step, and the time of each phase is recorded. The useful measure is **downtime**: the time from the fault being observable to service being verified again.

### 2.4 Evidence and integrity

A result that cannot be re-checked is weak evidence. LinuxForge writes every run as an **evidence bundle**: a directory of JSON, CSV and log files, a static HTML report, a `manifest.json` and a `SHA256SUMS` file. `linuxforge verify-evidence` recomputes every hash and checks that the manifest agrees with the result.

This proves **integrity**: the bundle was not modified after it was written. It does not prove **authorship**, because anyone who can rewrite the whole bundle can recompute the checksums. Signing would be needed for that, and it is outside the scope of 1.0.

### 2.5 Measurement

Timing small operations on a virtualised host is noisy. Hyper-V schedules the WSL2 virtual machine, and caches warm up over the first runs. The benchmark method follows standard practice [6]:
- warm-up runs that are recorded but not summarised;
- at least 30 measured trials;
- a monotonic clock (`time.monotonic_ns()`);
- robust statistics (median, minimum, maximum, 95th percentile);
- no 99th percentile below 100 observations;
- every failed trial kept;
- a full record of the environment.

Results are stated for one host only.

---

## 3. Requirements, scope and safety boundaries

### 3.1 Requirements

Phase 0 turned the MDP and the syllabus into **409 requirements** in 30 groups. Examples:
- CORE-001..020: core engine;
- SEC-001..020: security;
- FLT-01..10: faults;
- REC-001..012: recovery;
- BENCH-01..08: benchmarks;
- EVD-001..015: evidence;
- TST-01..14: testing;
- ACC-A01..A20: release acceptance.

It also produced **190 syllabus traceability rows**. Both matrices are generated by one script (`docs/phase0/build_matrices.py`), never edited by hand, and checked for consistency on every gate.

Each row has exactly one status:

| Status | Meaning |
|---|---|
| VERIFIED | Executed, with checksummed evidence |
| DEMONSTRATED | A guided walk-through with recorded host evidence |
| DOCUMENTED | A case study, not executed |
| IMPLEMENTED | Code exists, not yet verified |
| BLOCKED | Needs owner authorization |
| DONE | A process or document item completed |

Demonstrated and documented items **never** count as verified.

### 3.2 Environment classes

| Class | Where | What is allowed |
|---|---|---|
| A | Native host | Read-only inspection; files only inside an owned 0700 workspace; signals only to processes LinuxForge started |
| B | Rootless container | Users, groups, ACLs, services, faults, resource limits, all inside labelled disposable containers |
| C | Disposable VM (Rocky Linux 9) | Partitioning, LVM, RAID, LUKS, SELinux, firewalld, IP configuration, NFS. Never on the host. |

### 3.3 Safety boundaries

LinuxForge is educational software, not a hardened sandbox. The boundaries it enforces, all tested, are:
- **No arbitrary commands.** YAML is data. Every step names one of 100 registered operations with a strict parameter model. There is no `shell=True`, no `eval` and no string-built command line.
- **Bounded execution.** Each subprocess is an argv list of an allowlisted program, with a fixed `PATH`, a timeout and capped output. Its process group is killed on timeout, escalating from SIGTERM to SIGKILL.
- **No root, no sudo.** The CLI refuses to run as root, and no operation uses sudo.
- **Host files.** Writes happen only inside the owned workspace. Files are opened with `O_NOFOLLOW` and `O_NONBLOCK` through directory descriptors. Deletion is allowed only for paths in the run's ownership ledger.
- **Storage guard.** Physical and unspecified block devices (`/dev/sd*`, `/dev/nvme*`, `/dev/mapper/*`, `/mnt/c`) are refused before anything runs.
- **Containers.** Containers are rootless, labelled, capability-dropped and limited. Ports bind to 127.0.0.1 only. Cleanup never prunes, and never removes a container without both ownership labels.
- **Redaction.** The host name, user name, home path, host IP addresses and MAC addresses are removed from evidence.

**Stop conditions.** LinuxForge stops and reports BLOCKED if it cannot prove that it owns a target, or that the target is isolated. During the project, every privileged or outward-facing action needed the student's explicit approval: installing packages, Docker access mode, KVM access, and any push or publication.

---

## 4. Architecture

### 4.1 Layers

The MDP describes seven layers: hardware, operating system, backends, adapters, engines, orchestration and interface. In LinuxForge these are package boundaries, not class hierarchies:

```mermaid
flowchart LR
    Y["Experiment YAML (data only)"] --> V["Strict schema (Pydantic)"]
    V --> R["Closed operation registry (100 handlers)"]
    R --> L["Run lifecycle"]
    L --> N["Native backend: read-only host + owned workspace"]
    L --> D["Rootless Docker backend: run containers + Compose lab"]
    L -. guided only .-> M["Disposable Rocky VM (class C)"]
    N & D --> X["Bounded executor: argv, timeouts, output caps"]
    L --> E["Evidence bundle + report.html + SHA256SUMS"]
```

*Figure 1: LinuxForge architecture as built. Source: `ARCHITECTURE.md` §0.*

| Layer | Package (`src/linuxforge/`) | Role |
|---|---|---|
| Interface | `cli.py` | 12 commands; human and `--json` output; markup-free, escaped terminal output |
| Orchestration | `core/schema.py`, `yamlsafe.py`, `catalogue.py`, `registry.py`, `capabilities.py`, `suites.py` | Load and validate experiments; the closed registry; capability discovery; suites |
| Engines | `core/executor.py`, `lifecycle.py`, `assertions.py`, `recovery.py`, `history.py`, `benchmarking/`, `evidence/` | Safe execution, the run state machine, assertions, recovery, history, benchmarks, evidence |
| Adapters | `operations/` (10 modules) | The 100 operations: 28 read-only, 42 workspace, 30 lab |
| Backends | `backends/native.py`, `backends/docker.py`, `lab/` | Host, run containers, Compose lab (plan, PKI, environment, clients) |
| Safety | `safety/guards.py`, `safety/storage.py` | Root refusal, redaction, path and storage guards |

The code base is 10,484 lines of Python in `src/` and 7,284 lines of tests. It has five runtime dependencies (Typer, Rich, Pydantic, PyYAML, Jinja2) and no Docker SDK: Docker is driven through its CLI as argv subprocesses.

### 4.2 The run lifecycle

```
LOAD → VALIDATE → CAPABILITY CHECK → PREPARE → EXECUTE / FAULT → ASSERT → RECOVER → CLEANUP → EVIDENCE → STATUS
                    └── missing capability → BLOCKED (cleanup and evidence are still written)
```

*Figure 2: lifecycle.*

The final status is the worst of all outcomes, in the order **ERROR > TIMEOUT > FAIL > BLOCKED > SKIP > PASS**. Two rules make this strict:
- **A failed recovery or an unverified cleanup can never yield PASS.** Each forces at least FAIL. Both cases are tested directly (TST-09).
- **Interruption still cleans up.** On Ctrl-C (SIGINT) or SIGTERM the run is recorded as ERROR, and cleanup still runs (TST-10).

### 4.3 An experiment definition

```yaml
id: EXP-009
title: File permissions
env_class: A
backend: native
steps:
  - id: make
    op: ws_create_file          # registered operation, typed parameters
    params: {path: lab/secret.txt, content: "x", mode: "0600"}
  - id: stat
    op: ws_stat
    params: {path: lab/secret.txt}
assertions:
  - {name: mode_is_0600, step: stat, output: mode, equals: "0600"}
cleanup:
  - {op: ws_remove, params: {path: lab/secret.txt}}
```

*Figure 3: a shortened experiment definition (illustrative; the real file is `experiments/filesystem/EXP-009.yaml`).*

The schema forbids unknown fields. It checks every step's parameters against the operation's model, every timeout against the operation's maximum, and every assertion against the outputs that the operation declares. A state-changing step without cleanup is rejected.

---

## 5. Implementation

### 5.1 Command-line interface

| Command | Purpose |
|---|---|
| `doctor` | Read-only capability discovery: OS, kernel, cgroups, rootless Docker, programs, package manager, KVM |
| `list`, `inspect` | The 60-experiment plan with honest states; validate one experiment without running it |
| `run` | One experiment, a suite (`--suite`) or all of them; `--dry-run` executes nothing |
| `fault` | One fault scenario: inject, detect, restore, verify |
| `benchmark` | A campaign of warm-ups and measured trials with raw CSV |
| `report`, `verify-evidence` | Offline HTML report of a verified bundle; integrity check |
| `coverage` | Planned, implemented and verified-here counts per experiment, fault and syllabus ID |
| `history` | Recorded runs (SQLite), read-only |
| `cleanup` | Remove leftovers that LinuxForge owns; never prunes |
| `lab up/down/status` | The default Compose lab |

### 5.2 Native experiments (class A)

Twenty-three of the 36 verified experiments are native (including the five Bash experiments, §5.4):
- distribution and kernel detection;
- package inventory (read-only);
- environment variables;
- the directory structure;
- file lifecycle, links, search and permissions inside the owned workspace;
- processes, priorities and jobs, using processes that LinuxForge itself starts;
- CPU, memory, devices and disk usage;
- host network interfaces, addresses and host-name properties.

The host-network experiment (EXP-019) shows the privacy rules at work. It counts addresses by family and scope, and checks that the host name is set, valid under RFC 1123 and consistent with `/etc/hostname` and `/etc/hosts`. **It never records the name or any address.**

### 5.3 Container experiments (class B) and the default lab

**Single-container experiments** cover users, groups, account locking, ACLs, umask and cron. They run in a disposable per-run container, with no network and a read-only root filesystem by default.

**The default lab** is a rootless Docker Compose project with five services:
- `dns`: an authoritative zone;
- `ssh`: key-only SSH;
- `web`: Apache with TLS from a local CA generated per lab, serving an "Experiment Registry" PHP application;
- `db`: MariaDB, on an internal backend network only;
- `client`.

`lab up` chooses a lab subnet that collides with no host route or Docker network (here 10.213.7.0/24 and 10.213.8.0/24), and publishes HTTP, HTTPS and SSH on 127.0.0.1 only.

```
EXP-035 LAMP over HTTPS: PASS
  pass https_verified: equal            pass injection_rejected: equal
  pass cert_cn: equal                   pass injection_no_rows: equal
  pass seeded_rows: equal               pass registered_201: equal
  pass database_mariadb: contained      pass run_status: equal
  pass filter_excludes_lamp: absent as required
  pass db_not_published: absent as required
cleanup verified: True
```

*Figure 4: real output of EXP-035, rearranged into two columns (16 assertions in total). Source: `docs/day7/demo_rehearsal_2026-12-09.txt`.*

EXP-035 verifies five things:
- the certificate chain against the lab CA, with hostname checking;
- that the application reads and writes the database;
- that an SQL-injection attempt is rejected;
- that the database port is not published;
- that cleanup leaves nothing behind.

EXP-033 verifies key-based SSH and includes a **negative control**: an unauthorized, freshly generated ed25519 key must be refused, and must produce no command output.

### 5.4 Bash lab scripts

27 Bash scripts are tested: 25 numbered lab scripts (SCR-01..25) plus 2 helpers. They cover:
- backup and restore with tar;
- log analysis;
- user reports;
- disk-usage alerts;
- file renaming, which must cope with spaces, leading dashes and newlines in file names;
- process watchers;
- menu-driven tools.

Every script passes `bash -n` and ShellCheck. Together they are exercised by 139 test cases, including hostile file names and archive-traversal attempts. Five experiments (EXP-043..046, 048) run packaged scripts through the bounded executor.

### 5.5 Container isolation and limits

EXP-053 verifies isolation from inside a run container:
- all seven namespaces differ from the host's;
- only loopback networking exists;
- the init process is PID 1;
- capabilities stay below the host's bounding set.

EXP-054 verifies that cgroup v2 limits are **enforced**, not merely configured:
- with `pids.max` at 128, forks beyond the limit are refused;
- a 256 MiB allocation under `memory.max` 128 MiB is OOM-killed (exit 137), and the container survives.

### 5.6 Evidence and the HTML report

Each run writes these files:
- `result.json`, `assertions.json`, `recovery.json`, `cleanup.json`, `environment.json`;
- `metrics.csv`, `stdout.log`, `stderr.log`;
- a copy of the experiment;
- `report.html`;
- `manifest.json` and `SHA256SUMS`.

The bundle is written to a temporary directory and renamed into place atomically.

`report.html` is rendered by Jinja2 with autoescaping and a Content-Security-Policy of `default-src 'none'`. It contains no scripts or external resources, and a test shows that hostile content in any field is escaped.

The verifier rejects:
- modified files;
- symlinks and special files;
- duplicate JSON keys and non-finite numbers;
- excessive nesting;
- a manifest that disagrees with the result.

---

## 6. Fault injection and recovery

### 6.1 Engine

A fault scenario declares six parts:
1. a **baseline probe**, which must be healthy before anything is done;
2. an **injection**, an operation on an owned resource;
3. a **confirmation**, which shows the fault took effect;
4. **detection**, which polls the probe until it fails, within a deadline;
5. **restoration**, a recovery operation;
6. **verification**, a read-only check that the original function is back.

The engine (`core/recovery.py`) records each phase with `time.monotonic_ns()`, retries within bounded attempts, and stores everything in `recovery.json` (requirements REC-001..012).

Its rules:
- Restarting is not recovery. The scenario passes only when **verification** passes. For FLT-01 that means HTTPS works again with the **same certificate and issuer**, and the application still answers with its data.
- A probe that lies is caught: a probe reporting healthy while the fault is present fails the run. This is tested.

### 6.2 Scenarios verified

| ID | Fault (owned resource only) | Recovery and verification |
|---|---|---|
| FLT-01 | Stop the lab web service | Restart; HTTPS with the same certificate; application rows intact |
| FLT-02 | Terminate a process LinuxForge started | Start a replacement; it answers on its port |
| FLT-06 | Change permissions of a test file | Restore the mode; expected access works |
| FLT-07 | Modify a test file | Restore it; the original SHA-256 matches |
| FLT-10 | Stop an owned container | Start it; the service is functional |

```
FLT-01 Stop test web service, HTTPS health restored: PASS
  pass lab_up  pass web_was_stopped  pass detected  pass recovered
  pass same_certificate  pass same_issuer  pass registry_answers  pass registry_rows
  step recovery.detect: error: ConnectionRefusedError: [Errno 111] Connection refused
recovery: detected=True recovered=True attempts=1 cleanup=0.111s confirmation=0.786s
          detection=0.001s restoration=2.116s
cleanup verified: True
```

*Figure 5: real output of FLT-01, with the assertion lines condensed. Source: `docs/day7/demo_rehearsal_2026-12-09.txt`.*

The `ConnectionRefusedError` line is the detection probe **correctly observing the fault**. It is recorded rather than hidden.

### 6.3 A defect found by an honest failure

On Day 4, FLT-01 first **FAILED**. The web service never came back after a stop. The engine reported this correctly instead of declaring success after the restart command. Two root causes were found:
- the lab images deleted their secrets on first start;
- the init process lacked the capability to signal its child.

The fix (D4-DEF-002, High) made the lab services restartable. The same review found D4-DEF-001 (High): the start operation reported success for a crash-looping service. This experience is the main argument for the "verification, not restart" rule.

---

## 7. Testing, security audit and measured results

### 7.1 Test suite

| Measure | Value | Source |
|---|---|---|
| Tests collected and passed (`make check`, rootless Docker up) | 1102 / 1102 at G6; **1103 / 1103** on the release candidate (one D7-DEF-002 regression test added); 0 failed, 0 errors, 0 skipped | `docs/day6/g6_verification_2026-12-09_r2.txt`; `docs/day7/g7_verification_2026-12-09_r2.txt` |
| By marker (overlapping) | unit 414, integration 255, security 438, regression 112, cli 49, recovery 31, docker 37, vm 0 | same |
| CI steps run locally (`make ci`, no Docker) | 1065 passed, 37 deselected (not counted as passed) | `docs/day6/ci_local_2026-12-09_r2.txt` |
| Installed wheel on CPython 3.12.16 / 3.13.18 / 3.14.4 | 1065 passed on each | G6 record |
| Line coverage | 5541 / 5778 = **95.90%** | `COVERAGE_IMPROVEMENT_REPORT.md` |
| Branch coverage | 1470 / 1632 = **90.07%** | same |
| Safety-critical modules (11) | ≥ 95.9% line each; 4 at 100% | same |

Line and branch coverage are reported separately. No exclusions were added to raise them: the three `pragma: no cover` lines in the code base predate the audit.

### 7.2 Retrospective adversarial audit

After Day 5, before the feature freeze was finalised, the student ordered a retrospective audit of Days 1-5. It had two parts:
- a per-day review in five stages;
- eight adversarial security campaigns (A-H), run only against LinuxForge's own disposable resources.

| Campaign | Target | Defects |
|---|---|---|
| A | Executor: subprocesses, timeouts, process groups | HRD-001, 002 |
| B | Owned workspace: FIFOs, permissions, links, stale cleanup | HRD-003..007 |
| C | Evidence integrity, JSON parsing, redaction | HRD-008..013 |
| D | Operation parameters: a 200-case hostile corpus over every string parameter | HRD-014..016 |
| E | Bash scripts: awkward names, archive traversal | HRD-017..020 |
| F | Lab services: LAMP, TLS, SSH, container runtime | HRD-021..023 |
| G | Recovery engine, CSV export, terminal output | HRD-024, 025 |
| H | Supply chain: pins, licences, CI permissions, secrets | H-01..H-05 |

The audit found **28 defects** (HRD-001..028):
- none Critical or High;
- 8 Medium, 2 Low-Medium, 18 Low.

All 28 were fixed, each with a regression test, except HRD-027, a case-study correction closed by review. Examples:
- **HRD-003:** a FIFO swapped in for an owned file could hang the run forever. Fixed with `O_NONBLOCK`.
- **HRD-025:** text from the system under test could inject terminal markup or escape sequences into LinuxForge's own output. Fixed with a markup-free, control-character-escaping console.
- **HRD-024:** benchmark CSV cells could start with `=` and run as spreadsheet formulas. They are now neutralised.
- **HRD-028:** the archive-extraction operation had never worked, because of an invalid pair of `tar` options. No experiment used it, so only a new test exposed it.

After the audit, gates G1-G5 were **re-run** on the audited commit, and all 70 checks passed (`POST_AUDIT_GATES.md`). The project's register (`DEFECT_CLOSURE_MATRIX.csv`) now holds 53 defects, all closed (the last, D7-DEF-002, a misleading CLI message found by the G7 run itself).

### 7.3 Benchmark results (this host only)

Each campaign ran 3 warm-ups and then 30 measured trials. Every trial is kept in `trials.csv`.

| Benchmark | Target | Measure | Median | P95 | Min-max |
|---|---|---|---|---|---|
| BENCH-01 Execution overhead | EXP-001 | overhead | 67.7 ms | 92.5 ms | 62.1-101.3 ms |
| BENCH-02 Permission restoration | FLT-06 | downtime | 0.2 ms | 0.4 ms | 0.2-0.4 ms |
| BENCH-06 File restoration | FLT-07 | downtime | 12.6 ms | 15.3 ms | 7.8-15.4 ms |
| BENCH-03 Process recovery | FLT-02 | downtime | 51.6 ms | 52.4 ms | 51.2-52.4 ms |
| BENCH-05 Container recovery | FLT-10 | downtime | 506.6 ms | 748.4 ms | 392.5-811.9 ms |
| BENCH-04 Apache recovery | FLT-01 | downtime | 2170.7 ms | 2363.8 ms | 1953.0-2364.0 ms |
| BENCH-08 Report generation | EXP-001 | total | 1.14 ms | 1.34 ms | 1.00-1.35 ms |

*Table: qualifying campaigns of 2026-12-08 (`docs/day5/benchmarks/`).*

![Recovery downtime per fault campaign](../day7/benchmark_downtime.svg)

*Figure 6: recovery downtime, log scale. Dot = median, tick = P95, line = min-max. Generated from the tracked data by `scripts/benchmark_chart.py`.*

**Interpretation:**
- Downtime spans four orders of magnitude, and the cost is dominated by what has to restart:
  - changing a mode bit back takes about 0.2 ms;
  - restoring a file and re-hashing it takes about 13 ms;
  - starting a replacement process and waiting for its port takes about 52 ms;
  - restarting a container takes about half a second;
  - restarting Apache inside a container and completing a verified TLS handshake takes about 2.2 s.
- The process and Apache campaigns have tight spreads: P95 is within 1.6% and 9% of the median. The container campaign is wider: its P95 is 48% above the median. This is consistent with container start being the noisiest step on a virtualised host.
- BENCH-01, BENCH-03 and BENCH-06 were re-run on the post-audit commit (`docs/hardening/g5_requalification_2026-12-09.txt`). The medians were 61.9 ms, 52.55 ms and 12.45 ms, against 67.7 ms, 51.6 ms and 12.6 ms on Day 5. The audit therefore did not make the engine slower.

### 7.4 Clean installation and reproducibility

- **Python 3.12, 3.13 and 3.14.** The wheel installs with the pinned dependency set, passes 1065 tests against the installed package, and runs and verifies EXP-001, 002 and 009 from outside the repository.
- **Source distribution.** The sdist installs and runs.
- **Fresh clone.** A clone of the repository followed the README quick start, command by command (`docs/day7/quickstart_rerun_2026-12-09.txt`).
- **Lab reproducibility.** The lab was brought up and down twice from a clean state with the same services healthy (G3).

---

## 8. Syllabus mapping

All 190 syllabus traceability rows (units, practicals, course project, term work and lab outcomes) have a status in `SYLLABUS_TRACEABILITY_MATRIX.md`:

| Status | Rows |
|---|---|
| VERIFIED | 62 |
| IN_PROGRESS (partly verified) | 10 |
| DEMONSTRATED | 2 |
| DOCUMENTED | 39 (33 before the Day 7 U1 case study) |
| NOT_STARTED | 77 (83 before it) |

| Area | Verified (rows) | Main gaps |
|---|---|---|
| U1 Open-source software | 1 of 7 | The six concept rows are DOCUMENTED by the case study `docs/case_studies/open_source_software.md` |
| U2 Installation and architecture | 10 of 18 | Installation methods and GRUB need the VM (guided) |
| U3 Networks and servers | 8 of 19 | DHCP, NFS, Samba, FTP, routing changes (class C, or optional services) |
| U4 Bash scripting | 16 of 21 | su to root (needs an interactive TTY) |
| U5 Security and virtualization | 1 of 18 | SELinux, firewalld and encryption are class C; KVM is DEMONSTRATED |
| U6 Advanced OS (IoT, cloud) | 1 of 25 | Case studies by design (DOCUMENTED); Docker is verified |
| Practicals LAB02, 03, 09 (commands, processes, LAMP) | 17 of 18 | — |
| Practical LAB04 (storage) | 0 of 10 | Destructive storage is BLOCKED pending owner authorization, even in the VM |

The rows are counted from the matrix. The U1 case study was added on Day 7 and moves the six U1 concept rows from NOT_STARTED to DOCUMENTED; documented rows are still not verified.

A "reference" to a syllabus ID by a verified experiment is not full coverage of that topic. `linuxforge coverage` therefore reports the referenced IDs (74) separately from the matrix's row statuses.

---

## 9. Limitations

### 9.1 Scope not implemented

- 24 of 60 planned experiments:
  - class C storage, networking, SELinux, firewalld and virtualization in the VM;
  - the optional Samba, FTP, TFTP, Squid, SMTP and TELNET services.
- 5 of 10 fault scenarios: CPU, memory and disk-fill loads, among others.
- One benchmark (BENCH-07).

### 9.2 One host

All results come from one WSL2 host. No other distribution, architecture or cgroup v1 system was tested, and no claim is made for them. Rootless Docker on this host cannot enforce disk-I/O limits (`io.max`) or CPU pinning (`cpuset`), so these were not tested.

### 9.3 Evidence and security

- Evidence integrity is not authenticity: bundles are not signed.
- A same-user process can race the owned workspace. The design narrows the window but cannot close it.
- Redaction cannot recognise secrets that an author types into free-text fields.

### 9.4 Process

- **No hosted CI.** The GitHub Actions workflow has never run on GitHub, because push is not approved. Its steps were run locally.
- **No independent review.** All reviews, including the security audit, were internal self-reviews by the same AI agent that wrote the code. MDP acceptance item A18 (a separate review) is met under the student's decision A10 only in that sense. Independent review is recorded as **outstanding**.
- **Supply chain.** Dependencies are pinned by version, not hash. CI actions are pinned by tag, not commit. No vulnerability-database scan was run.
- **No screenshots.** The figures are real terminal output and a chart generated from real data. No screenshots were taken, because no screen-capture tool was used in the build environment. The HTML reports can be opened from any evidence bundle.

---

## 10. Conclusion

LinuxForge 1.0 shows that Linux laboratory work can be made safe, repeatable and verifiable on a student laptop. The minimum targets were met or exceeded:
- 36 verified experiments;
- 25 Bash lab scripts;
- 5 verified fault scenarios;
- 7 qualifying benchmark campaigns;
- 1103 passing tests.

The project's safety rules, a closed operation registry with no shell and ownership-checked cleanup in particular, held up under a retrospective adversarial audit. That audit found 28 defects, none critical or high, and each fix is guarded by a regression test.

The most useful engineering lesson was the value of **honest failure**. Three failures were reported as FAIL rather than PASS, and each exposed a real defect:
- the FLT-01 recovery that did not recover;
- the Day 6 installation test that failed against the installed package;
- the archive operation that had never worked.

A tool that reports such failures is more useful for teaching than one that always reports success.

**Future work** is out of scope for this time-bounded project (no roadmap is planned). The natural extensions are:
- the class C laboratories in a disposable VM;
- the remaining fault scenarios;
- signed evidence;
- a hosted CI run and an independent review.

**Maintenance statement.** LinuxForge is a completed, time-bounded educational engineering project. No active feature development, LTS or production support is planned. Source, documentation and available evidence remain under the Apache-2.0 licence. Supported claims refer to the verified release environment and date (2026-12-09).

---

## 11. References

1. *Skill Lab – Linux (ETL403)* syllabus document (`Skill Lab - Linux.pdf`). Local copy; SHA-256 in `docs/phase0/pdf_checksums.sha256`.
2. *LinuxForge 1.0 Master Development Plan*. Local copy; SHA-256 in `docs/phase0/pdf_checksums.sha256`.
3. M. Kerrisk. *The Linux Programming Interface*. No Starch Press, 2010.
4. Linux kernel documentation: *Control Group v2*. https://docs.kernel.org/admin-guide/cgroup-v2.html
5. A. Basiri et al. "Chaos Engineering". *IEEE Software* 33(3), 2016.
6. A. Georges, D. Buytaert, L. Eeckhout. "Statistically Rigorous Java Performance Evaluation". *OOPSLA*, 2007.
7. Docker documentation: *Run the Docker daemon as a non-root user (Rootless mode)*. https://docs.docker.com/engine/security/rootless/
8. OWASP. *CSV Injection* and *Cross Site Scripting Prevention Cheat Sheet*. https://owasp.org
9. Python Software Foundation. *subprocess: Subprocess management*. https://docs.python.org/3/library/subprocess.html
10. CycloneDX specification 1.5. https://cyclonedx.org/specification/overview/

---

## Appendix A: commands and records

| Claim | Command | Record |
|---|---|---|
| Gates G1-G5 after the audit | `bash scripts/g1_verify.sh` … `g5_verify.sh` | `docs/hardening/g{1..5}_requalification_2026-12-09.txt` |
| Gate G6 | `bash scripts/g6_verify.sh <ci log>` | `docs/day6/g6_verification_2026-12-09_r2.txt` (run 1 FAILED, kept) |
| Demo sequence | `bash scripts/demo.sh` | `docs/day7/demo_rehearsal_2026-12-09.txt` |
| README quick start from a fresh clone | `bash scripts/quickstart_check.sh` | `docs/day7/quickstart_rerun_2026-12-09.txt` |
| Coverage | `scripts/coverage_summary.py <json> --critical` | `docs/hardening/coverage_2026-12-09.json` |
| Benchmarks | `linuxforge benchmark BENCH-NN` | `docs/day5/benchmarks/` |
| Defects | — | `DEFECT_CLOSURE_MATRIX.csv` |
| Release acceptance A01-A20 | `bash scripts/g7_verify.sh` | `RELEASE_ACCEPTANCE.md`, `docs/day7/g7_verification_2026-12-09_r2.txt` (run 1 kept) |

## Appendix B: glossary

| Term | Meaning |
|---|---|
| Bundle | The directory of evidence for one run |
| Campaign | A benchmark: warm-ups plus measured trials |
| Class A/B/C | Native host / rootless container / disposable VM |
| Downtime | Detection plus restoration time of a fault |
| Owned | Created by LinuxForge in this run and recorded in its ledger or labels |
| P95 | The 95th percentile by nearest rank |
| Rootless Docker | The Docker daemon running inside an unprivileged user namespace |
