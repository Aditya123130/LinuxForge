# LinuxForge 1.0 — Requirements Matrix

Machine-readable form: [`docs/traceability/REQUIREMENTS_MATRIX.csv`](REQUIREMENTS_MATRIX.csv). Both files are generated from
[`scripts/build_matrices.py`](../../scripts/build_matrices.py); edit the generator, then run
`python3 scripts/build_matrices.py` (CI/consistency check: `--check`). Tables between `GENERATED` markers
are overwritten by the generator.

## How requirements were extracted
- **MDP** = `LinuxForge_1.0_Master_Development_Plan-1.pdf` (24 pages), **SYL** = `Skill Lab - Linux.pdf` (6 pages). Page numbers are PDF pages; SYL printed page = PDF page + 139.
- The MDP defines ID *ranges* (e.g. `FS-001–021`) with a prose list of topics. Phase 0 assigned one ID per listed topic, in the order written. Where the prose list was shorter than the range, compound items were split (FS: file/directory lifecycle and hard/symbolic links; NET: static/dynamic addressing and latency/loss; SEC: user/group management; EVD: the two viewer/missing-evidence rules on p.10). These splits are Phase 0 interpretations, flagged here so the reviewer can challenge them.
- IDs not in the MDP were added only to make implicit plan text traceable: `SUB-` (12 subsystems), `SVC-` (service catalogue rows and rules), `SCR-COV/QA`, `ADV-`, `BM-` (benchmark method), `CLI-`, `PKG-`, `TST-`, `NEG-`, `SAFE-`, `PROC-`, `GATE-`, `ACC-`, `REL-`, `MET-`. No requirement was dropped or weakened.
- **S10** is inferred: MDP section 08 (virtualization, cloud, IoT) is the only engineering section without an S-number.

## Vocabularies
| Column | Values |
|---|---|
| `priority` | `MIN` release requirement · `TGT` target · `STR` stretch (MDP p.3, p.22: minimum targets are release requirements) |
| `env_class` | `A` native safe (read-only or project-owned workspace) · `B` Docker-isolated · `C` disposable VM · `D` guided demonstration · `E` technical case study · `-` not environment-specific |
| `coverage_planned` | `IMPL` executable · `DEMO` guided · `CASE` case study · `DOC` documentation deliverable · `PROC` process/gate |
| `status` | `NOT_STARTED` · `IN_PROGRESS` · `IMPLEMENTED` · `VERIFIED` (executed, PASS, evidence) · `DEMONSTRATED` · `DOCUMENTED` · `BLOCKED` · `NOT_COVERED` · `DONE` (Phase 0 process/governance items only) |

`DEMO` and `CASE` rows can never count toward "verified experiments" (MDP p.23).

Actual statuses and their evidence are recorded in `STATUS_UPDATES` inside the generator (never by editing the CSV).
For code requirements, `VERIFIED` means the automated tests named in the `evidence` column were executed and passed
locally on the recorded date; for experiments it means an executed PASS run whose evidence bundle verified.
`IMPLEMENTED` means code exists but its required verification (review, hosted CI, later-day scope) is still open.

## Priority assignment for counted metrics (Phase 0 proposal)
| Metric | MIN set (release blocker) | TGT additions | STR additions |
|---|---|---|---|
| Experiments (≥30 / 45 / 60) | 32 class A/B experiments (2 spare) | 15, incl. services, cron, Docker limits, 5 VM | 13 remaining VM experiments |
| Scripts (≥15 / 25) | SCR-01…12, 18, 19, 23 (covers all LAB10 a–i + calculator + cron) | the other 10 | — |
| Faults (≥5 / 8 / 10) | FLT-01, 02, 06, 07, 10 (MDP recommendation) | FLT-03, 04, 05 | FLT-08, 09 |
| Benchmarks (≥3 / 5 / 8) | BENCH-01, 03, 06 (none need Docker) | BENCH-04, 05 | BENCH-02, 07, 08 |

The minimum set deliberately avoids depending on the VM, so a VM delay cannot block release gate A05.

## Summary
<!-- BEGIN GENERATED:req-summary -->
| Category | Count | MIN | TGT | STR | Verified | Implemented | In progress | Done (process) |
|---|---|---|---|---|---|---|---|---|
| Subsystem | 12 | 12 | 0 | 0 | 5 | 0 | 7 | 0 |
| Core | 20 | 20 | 0 | 0 | 20 | 0 | 0 | 0 |
| System | 15 | 15 | 0 | 0 | 15 | 0 | 0 | 0 |
| Filesystem | 21 | 11 | 2 | 8 | 13 | 0 | 0 | 0 |
| Networking | 18 | 7 | 4 | 7 | 7 | 0 | 1 | 0 |
| Service | 11 | 6 | 5 | 0 | 5 | 0 | 2 | 0 |
| Bash script | 27 | 17 | 10 | 0 | 27 | 0 | 0 | 0 |
| Security | 20 | 8 | 12 | 0 | 7 | 0 | 1 | 0 |
| Fault | 10 | 5 | 3 | 2 | 5 | 0 | 0 | 0 |
| Recovery | 12 | 12 | 0 | 0 | 12 | 0 | 0 | 0 |
| Advanced OS | 12 | 9 | 3 | 0 | 2 | 0 | 0 | 0 |
| Benchmark | 8 | 3 | 2 | 3 | 7 | 0 | 0 | 0 |
| Benchmark method | 10 | 10 | 0 | 0 | 10 | 0 | 0 | 0 |
| Evidence | 15 | 15 | 0 | 0 | 15 | 0 | 0 | 0 |
| Experiment | 60 | 32 | 15 | 13 | 36 | 0 | 0 | 0 |
| CLI | 20 | 20 | 0 | 0 | 20 | 0 | 0 | 0 |
| Packaging | 11 | 11 | 0 | 0 | 5 | 0 | 1 | 5 |
| Testing | 14 | 14 | 0 | 0 | 13 | 1 | 0 | 0 |
| Negative test | 11 | 11 | 0 | 0 | 11 | 0 | 0 | 0 |
| Safety | 16 | 16 | 0 | 0 | 10 | 3 | 0 | 1 |
| Process | 15 | 15 | 0 | 0 | 0 | 0 | 0 | 4 |
| Daily gate | 7 | 7 | 0 | 0 | 0 | 0 | 1 | 6 |
| Acceptance gate | 20 | 20 | 0 | 0 | 16 | 0 | 4 | 0 |
| Release | 16 | 14 | 1 | 1 | 2 | 0 | 2 | 12 |
| Release metric | 8 | 8 | 0 | 0 | 6 | 0 | 0 | 2 |
| **Total** | **409** | **318** | **57** | **34** | **269** | **4** | **19** | **30** |
<!-- END GENERATED:req-summary -->

## Full matrix
<!-- BEGIN GENERATED:req-tables -->
### Subsystem

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| SUB-S01 | Core orchestration (CORE-001..020) | MDP p.5 | MIN | - | IMPL | D1 | All child requirements traced; subsystem has tests | VERIFIED | Hardening 2026-12-09: CORE-001..020 verified (CORE-004 closed by the audit) |  |
| SUB-S02 | System inspection (SYS-001..015) | MDP p.5 | MIN | - | IMPL | D2 | All child requirements traced; subsystem has tests | VERIFIED | Day 2 2026-12-08: SYS-001..015 verified (EXP-001..004, 015..019, 059) |  |
| SUB-S03 | Filesystem and storage (FS-001..021) | MDP p.5 | MIN | - | IMPL | D2 | All child requirements traced; subsystem has tests | IN_PROGRESS | Day 2 2026-12-08: FS-001..011, FS-020, FS-021 verified; FS-012..019 are class C storage (BLOCKED, owner authorization) |  |
| SUB-S04 | Networking (NET-001..018) | MDP p.6 | MIN | - | IMPL | D3 | All child requirements traced; subsystem has tests | IN_PROGRESS | Hardening 2026-12-09: NET-001/002/006/007/008/009/013 verified; NET-010 partial; class C items in the VM |  |
| SUB-S05 | Service catalogue (SVC-01..11) | MDP p.6 | MIN | - | IMPL | D3 | All child requirements traced; subsystem has tests | IN_PROGRESS | Day 3 2026-12-08: SVC-01/02/03/09/10 verified; SVC-04/11 partial; SVC-05..08 not implemented |  |
| SUB-S06 | Bash script catalogue (SCR-01..25) | MDP p.7 | MIN | - | IMPL | D2 | All child requirements traced; subsystem has tests | VERIFIED | Day 2 2026-12-08: SCR-01..25 implemented and tested; SCR-QA, SCR-COV verified |  |
| SUB-S07 | Security validation (SEC-001..020) | MDP p.7 | MIN | - | IMPL | D4 | All child requirements traced; subsystem has tests | IN_PROGRESS | Hardening 2026-12-09: SEC-001/002/003/005/017/019 verified; SEC-004 partial; SELinux/firewalld class C (not attempted) |  |
| SUB-S08 | Fault injection (FLT-01..10) | MDP p.8 | MIN | - | IMPL | D4 | All child requirements traced; subsystem has tests | IN_PROGRESS | Day 4 2026-12-08: FLT-01/02/06/07/10 verified (minimum 5 met); FLT-03/04/05/08/09 not implemented |  |
| SUB-S09 | Recovery contract (REC-001..012) | MDP p.8 | MIN | - | IMPL | D4 | All child requirements traced; subsystem has tests | VERIFIED | Day 4 2026-12-08: REC-001...REC-012 verified (core/recovery.py; docs/history/day4/g4_verification_2026-12-08.txt) |  |
| SUB-S10 | Virtualization, cloud and IoT (ADV-01..12) | MDP p.9 | MIN | - | IMPL | D5 | All child requirements traced; subsystem has tests | IN_PROGRESS | Day 5 2026-12-08: ADV-01/04 verified; ADV-02 demonstrated; ADV-03/05..12 documented; EXP-055/056/057 (class C) not implemented | S10 label inferred: MDP section 08 carries no S-number; S08/S09 and S11/S12 are explicit. |
| SUB-S11 | Benchmark methodology (BENCH-01..08, BM-01..10) | MDP p.10 | MIN | - | IMPL | D5 | All child requirements traced; subsystem has tests | IN_PROGRESS | Day 5 2026-12-08: 7 of 8 BENCH campaigns verified (BENCH-07, STR, not implemented); BM-01..10 verified |  |
| SUB-S12 | Evidence contract (EVD-001..015) | MDP p.10 | MIN | - | IMPL | D1 | All child requirements traced; subsystem has tests | VERIFIED | Day 5 2026-12-08: EVD-001...015 verified |  |

### Core

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| CORE-001 | YAML loading with safe loader | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_yaml_and_schema.py |  |
| CORE-002 | Schema validation rejecting unknown fields | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_yaml_and_schema.py |  |
| CORE-003 | OS discovery | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_capabilities_catalogue.py; linuxforge doctor |  |
| CORE-004 | Package discovery | MDP p.4-5,13 | MIN | - | IMPL | D2 | Unit + negative tests | VERIFIED | Hardening 2026-12-09: doctor reports the package manager, native programs and allowlisted programs without running them (core/capabilities.py, 2cfc551); tests/unit/test_capabilities_catalogue.py::test_core_004_package_discovery_finds_manager_and_programs_without_running_them; doctor in docs/history/hardening/g1_requalification_2026-12-09.txt |  |
| CORE-005 | Backend detection | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_capabilities_catalogue.py; docker/test_docker_smoke.py |  |
| CORE-006 | Registered operation handlers only | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_registry_status.py; security/test_allowlist.py |  |
| CORE-007 | Monotonic timeouts | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_executor.py; integration/test_lifecycle.py (timeouts) |  |
| CORE-008 | Bounded stdout/stderr capture | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_executor.py::test_output_cap_stops_runaway_writer |  |
| CORE-009 | Assertion engine | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_assertions.py |  |
| CORE-010 | Unique run IDs | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/integration/test_lifecycle.py::test_run_ids_are_unique |  |
| CORE-011 | Interrupt (SIGINT/SIGTERM) handling | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/integration/test_lifecycle.py::test_interrupt_is_error_and_cleanup_still_runs |  |
| CORE-012 | Cleanup runs after errors and interrupts | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/integration/test_lifecycle.py (interrupt, error and cleanup-failure cases) |  |
| CORE-013 | Status classification PASS/FAIL/ERROR/TIMEOUT/BLOCKED/SKIP | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/integration/test_lifecycle.py; unit/test_registry_status.py |  |
| CORE-014 | Dry run never mutates | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/integration/test_lifecycle.py::test_dry_run_executes_nothing |  |
| CORE-015 | Run history (SQLite) | MDP p.4-5,13 | MIN | - | IMPL | D2 | Unit + negative tests | VERIFIED | tests/unit/test_history_suites.py; cli/test_cli.py (history); suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt) |  |
| CORE-016 | Suite selection | MDP p.4-5,13 | MIN | - | IMPL | D2 | Unit + negative tests | VERIFIED | tests/unit/test_history_suites.py; experiments/suites.yaml; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt) |  |
| CORE-017 | Unknown operation rejection | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_yaml_and_schema.py::test_resolve_fails_closed |  |
| CORE-018 | Privilege detection | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/integration/test_lifecycle.py::test_root_is_blocked; cli/test_cli.py::test_root_refused |  |
| CORE-019 | Host protection guards | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/unit/test_workspace_guards.py |  |
| CORE-020 | Run summaries | MDP p.4-5,13 | MIN | - | IMPL | D1 | Unit + negative tests | VERIFIED | tests/cli/test_cli.py; result.json in every bundle |  |

### System

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| SYS-001 | /etc/os-release inspection | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-001; tests/unit/test_system_operations.py |  |
| SYS-002 | uname kernel/architecture | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-002; tests/unit/test_system_operations.py |  |
| SYS-003 | lscpu CPU inspection | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-018 |  |
| SYS-004 | /proc/meminfo inspection | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-018 |  |
| SYS-005 | free memory summary | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-018 |  |
| SYS-006 | ps process listing | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-015; tests/unit/test_day2_operations.py |  |
| SYS-007 | nice/renice on owned process | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-016; tests/unit/test_day2_operations.py | Unprivileged users may only lower priority (raise nice value). |
| SYS-008 | Owned process termination | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-015 (owned processes only; PID-reuse guard tested in unit/test_day2_operations.py) |  |
| SYS-009 | jobs/fg/bg job control | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-017 |  |
| SYS-010 | uptime | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-018 |  |
| SYS-011 | lsusb/lspci/lsblk device discovery | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-019 | lsusb/lspci absent on WSL host; use /sys or Docker image; WSL exposes virtual devices only. |
| SYS-012 | env/printenv | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-004 |  |
| SYS-013 | dpkg/rpm package query | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-003 | rpm/dnf verified only in Rocky/Fedora container or VM (class C fallback). |
| SYS-014 | apt/dnf read-only query | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-003 (read-only apt-cache policy query; nothing installed) | rpm/dnf verified only in Rocky/Fedora container or VM (class C fallback). |
| SYS-015 | who/w and journalctl | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-059 (who; journalctl --user) |  |

### Filesystem

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| FS-001 | File lifecycle | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-006 |  |
| FS-002 | Directory lifecycle | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-005, EXP-006 |  |
| FS-003 | Hard links | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-007 |  |
| FS-004 | Symbolic links | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-007 |  |
| FS-005 | find/grep search | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-008 |  |
| FS-006 | chown/chgrp ownership | MDP p.5 | MIN | B | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-013 (chown in the lab container); EXP-010 (chgrp to own group, chown EPERM) | chown to another user needs root: run in Docker lab container. |
| FS-007 | chmod permissions | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-009; tests/unit/test_workspace_guards.py, unit/test_workspace_operations.py |  |
| FS-008 | umask defaults | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-014 |  |
| FS-009 | POSIX ACL | MDP p.5 | MIN | B | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-013 | setfacl/getfacl not installed on host; run in Docker lab container. |
| FS-010 | File attributes lsattr/chattr | MDP p.5 | TGT | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-010 (lsattr) | lsattr is class A; chattr +i needs CAP_LINUX_IMMUTABLE: VM only. |
| FS-011 | df/du usage | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-020 |  |
| FS-012 | Partitioning (GPT, MBR primary/extended) | MDP p.5 | STR | C | IMPL | D2 | VM evidence or guided demo (class C) | NOT_STARTED |  | Never physical disks: virtual disk images/loop devices inside disposable VM. GPT and MBR also in storage guide (D). |
| FS-013 | mkfs filesystem creation | MDP p.5 | STR | C | IMPL | D2 | VM evidence or guided demo (class C) | NOT_STARTED |  |  |
| FS-014 | mount/unmount | MDP p.5 | STR | C | IMPL | D2 | VM evidence or guided demo (class C) | NOT_STARTED |  |  |
| FS-015 | fstab automated mount | MDP p.5 | STR | C | IMPL | D2 | VM evidence or guided demo (class C) | NOT_STARTED |  |  |
| FS-016 | Swap management | MDP p.5 | STR | C | IMPL | D2 | VM evidence or guided demo (class C) | NOT_STARTED |  |  |
| FS-017 | LVM | MDP p.5 | STR | C | IMPL | D2 | VM evidence or guided demo (class C) | NOT_STARTED |  |  |
| FS-018 | RAID (md) | MDP p.5 | STR | C | IMPL | D2 | VM evidence or guided demo (class C) | NOT_STARTED |  |  |
| FS-019 | LUKS encryption | MDP p.5 | STR | C | IMPL | D2 | VM evidence or guided demo (class C) | NOT_STARTED |  |  |
| FS-020 | SHA-256 integrity | MDP p.5 | MIN | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-058 |  |
| FS-021 | Backup and restore | MDP p.5 | TGT | A | IMPL | D2 | Integration test + evidence | VERIFIED | EXP-048 |  |

### Networking

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| NET-001 | Interface inspection | MDP p.6 | MIN | A | IMPL | D3 | Integration test + evidence | VERIFIED | Hardening 2026-12-09: lab interfaces (EXP-028) + host interfaces read-only, addresses counted never recorded (inspect_network_interfaces in EXP-019, 2cfc551); EXP-019 PASS run 20261209T005205Z-1cad8885 in docs/history/hardening/g2_requalification_2026-12-09.txt |  |
| NET-002 | IPv4/IPv6 addressing inspection | MDP p.6 | MIN | A | IMPL | D3 | Integration test + evidence | VERIFIED | Hardening 2026-12-09: lab IPv4 (EXP-028) + host IPv4/IPv6 addresses by scope, counted (EXP-019); EXP-019 PASS run 20261209T005205Z-1cad8885 in docs/history/hardening/g2_requalification_2026-12-09.txt |  |
| NET-003 | Static addressing | MDP p.6 | STR | C | IMPL | D3 | Integration test + evidence | NOT_STARTED |  |  |
| NET-004 | Dynamic addressing | MDP p.6 | STR | C | IMPL | D3 | Integration test + evidence | NOT_STARTED |  |  |
| NET-005 | DHCP lease assignment | MDP p.6 | STR | C | IMPL | D3 | Integration test + evidence | NOT_STARTED |  |  |
| NET-006 | DNS resolution | MDP p.6 | MIN | B | IMPL | D3 | Integration test + evidence | VERIFIED | EXP-029 (A, CNAME, PTR, NXDOMAIN, REFUSED for outside names) |  |
| NET-007 | Hostnames | MDP p.6 | MIN | A | IMPL | D3 | Integration test + evidence | VERIFIED | Hardening 2026-12-09: lab names forward/reverse (EXP-029) + host name properties (set, RFC 1123 valid, consistent with /etc/hostname and /etc/hosts; the name never recorded; inspect_hostname, 91aca5f) in EXP-019 PASS 20261209T005205Z-1cad8885 (docs/history/hardening/g2_requalification_2026-12-09.txt); changing the host name is out of scope |  |
| NET-008 | TCP/UDP sockets | MDP p.6 | MIN | B | IMPL | D3 | Integration test + evidence | VERIFIED | EXP-028 (TCP connect checks, closed port refused); EXP-029 (UDP DNS queries) |  |
| NET-009 | Connectivity checks | MDP p.6 | MIN | B | IMPL | D3 | Integration test + evidence | VERIFIED | EXP-028 (service reachability; no egress from the internal backend) |  |
| NET-010 | Routing | MDP p.6 | TGT | C | IMPL | D3 | Integration test + evidence | IN_PROGRESS | Day 3 2026-12-08: route table inspection in the lab client verified (EXP-028: no default route); routing configuration is class C (VM, EXP-032) | Route inspection is class A; route changes only inside VM or namespace. |
| NET-011 | IP forwarding | MDP p.6 | STR | C | IMPL | D3 | Integration test + evidence | NOT_STARTED |  |  |
| NET-012 | Linux bridging | MDP p.6 | STR | C | IMPL | D3 | Integration test + evidence | NOT_STARTED |  |  |
| NET-013 | SSH | MDP p.6 | MIN | B | IMPL | D3 | Integration test + evidence | VERIFIED | EXP-033 (key-only login, password refused, pinned host key enforced) |  |
| NET-014 | PuTTY / X11 GUI access | MDP p.6 | TGT | D | DEMO | D3 | Guided demo record | NOT_STARTED |  | PuTTY is a Windows client: guided demonstration only. |
| NET-015 | Network namespaces | MDP p.6 | TGT | C | IMPL | D3 | Integration test + evidence | NOT_STARTED |  | Proposal PCR-01: unprivileged user+net namespaces verified working on WSL; could run as class A. |
| NET-016 | Bandwidth/latency measurement | MDP p.6 | TGT | B | IMPL | D3 | Integration test + evidence | NOT_STARTED |  |  |
| NET-017 | Controlled latency (tc netem) | MDP p.6 | STR | B | IMPL | D3 | Integration test + evidence | NOT_STARTED |  | Lab container needs NET_ADMIN capability (not --privileged); host qdiscs never touched. |
| NET-018 | Controlled packet loss (tc netem) | MDP p.6 | STR | B | IMPL | D3 | Integration test + evidence | NOT_STARTED |  | Lab container needs NET_ADMIN capability (not --privileged); host qdiscs never touched. |

### Service

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| SVC-01 | Apache/HTTPS: expected body + verified lab TLS certificate | MDP p.6 | MIN | B | IMPL | D3 | Docker integration test + evidence | VERIFIED | EXP-034 (HTTP/HTTPS body, certificate verified against the lab CA), EXP-035 |  |
| SVC-02 | PHP/MariaDB: dynamic page + expected DB query | MDP p.6 | MIN | B | IMPL | D3 | Docker integration test + evidence | VERIFIED | EXP-035 (PHP + MariaDB: seeded rows, filtered query, injection-shaped input rejected) |  |
| SVC-03 | OpenSSH: authenticated test command | MDP p.6 | MIN | B | IMPL | D3 | Docker integration test + evidence | VERIFIED | EXP-033 (authenticated constant commands over SSH) |  |
| SVC-04 | DNS/DHCP: correct lookup and assigned lease | MDP p.6 | TGT | B | IMPL | D3 | Docker integration test + evidence | IN_PROGRESS | Day 3 2026-12-08: DNS verified (EXP-029); DHCP is class C (EXP-030, VM) | DNS is class B; DHCP is class C (VM) unless proven confined to an internal Docker network. |
| SVC-05 | NFS/Samba: read/write test file, checksum verified | MDP p.6 | TGT | B | IMPL | D3 | Docker integration test + evidence | NOT_STARTED |  | Samba is class B; kernel NFS server needs privileges: class C (EXP-036). |
| SVC-06 | FTP/TFTP: disposable file transfer, checksum matches | MDP p.6 | TGT | B | IMPL | D3 | Docker integration test + evidence | NOT_STARTED |  |  |
| SVC-07 | Squid/SMTP: proxy response and local mail receipt | MDP p.6 | TGT | B | IMPL | D3 | Docker integration test + evidence | NOT_STARTED |  |  |
| SVC-08 | TELNET: isolated legacy protocol comparison | MDP p.6 | TGT | B | IMPL | D3 | Docker integration test + evidence | NOT_STARTED |  |  |
| SVC-09 | LAMP Experiment Registry app (registration, history, filtering) | MDP p.6 | MIN | B | IMPL | D3 | Docker integration test + evidence | VERIFIED | EXP-035 (Experiment Registry: list, filter, register, query, delete in cleanup) |  |
| SVC-10 | Local CA / explicit trust; never disable TLS verification | MDP p.6 | MIN | B | IMPL | D3 | Docker integration test + evidence | VERIFIED | EXP-034/035: lab CA is the only trust anchor, host name checked; the system store rejects the lab certificate; tests/unit/test_lab_package.py (wrong CA, untrusted cert) |  |
| SVC-11 | Legacy services and DHCP never reach home/campus/public networks | MDP p.6 | MIN | B | IMPL | D3 | Docker integration test + evidence | IN_PROGRESS | Day 3 2026-12-08: backend network internal and DNS non-forwarding verified (EXP-028/029); no legacy service or DHCP exists yet (EXP-037..042 not implemented) |  |

### Bash script

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| SCR-01 | Logged-in users | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus LAB10-a. |
| SCR-02 | Create test user (with password) | MDP p.7; SYL p.5 | MIN | B | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative); positive path in the lab container: tests/docker/test_lab_session.py | Syllabus LAB10-b. Account scripts run only in disposable container. |
| SCR-03 | Modify test user | MDP p.7; SYL p.5 | MIN | B | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative); positive path in the lab container: tests/docker/test_lab_session.py | Account scripts run only in disposable container. |
| SCR-04 | Lock/unlock account | MDP p.7; SYL p.5 | MIN | B | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative); positive path in the lab container: tests/docker/test_lab_session.py | Account scripts run only in disposable container. |
| SCR-05 | Delete matching lines | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus LAB10-c. |
| SCR-06 | Even/odd checker | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus LAB10-d. |
| SCR-07 | File attributes | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus LAB10-e. |
| SCR-08 | Process attributes | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus LAB10-e,f. |
| SCR-09 | AWK count (chars/words/lines) | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus LAB10-g. |
| SCR-10 | AWK Fibonacci | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus LAB10-h. |
| SCR-11 | AWK patterns | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus LAB10-i. |
| SCR-12 | Scientific calculator | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) | Syllabus CP-01. |
| SCR-13 | CPU monitoring | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-14 | Memory monitoring | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-15 | Disk monitoring | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-16 | Connectivity check | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-17 | Service health | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-18 | Permission check | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-19 | Integrity check | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-20 | Backup | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-21 | Restore | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-22 | Health report | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-23 | Cron demo | MDP p.7; SYL p.5 | MIN | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative); positive path in the lab container: tests/docker/test_lab_session.py | Syllabus LAB03-f. |
| SCR-24 | Package report | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-25 | Cleanup | MDP p.7; SYL p.5 | TGT | A | IMPL | D2 | bats-style pytest + bash -n + ShellCheck | VERIFIED | scripts/bash_lab/*.sh; tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |
| SCR-COV | Cover shell types, variables, keywords, positional args, functions, conditionals, for/while/until, case, pipes, redirection, sed, AWK, cron, su, system info | MDP p.7 | MIN | A | IMPL | D2 | Topic checklist in traceability | VERIFIED | EXP-043, EXP-044 (scripts/bash_lab/bash_constructs.sh) |  |
| SCR-QA | All scripts pass bash -n and ShellCheck | MDP p.7,17 | MIN | A | IMPL | D2 | CI job | VERIFIED | 27 scripts: make shellcheck (ShellCheck + bash -n); tests/integration/test_bash_lab_scripts.py (bash -n, ShellCheck, positive + negative) |  |

### Security

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| SEC-001 | User management | MDP p.7 | MIN | B | IMPL | D4 | Integration test + evidence | VERIFIED | EXP-011 (lab container) |  |
| SEC-002 | Group management | MDP p.7 | MIN | B | IMPL | D4 | Integration test + evidence | VERIFIED | EXP-011 (lab container) |  |
| SEC-003 | Account lock/unlock | MDP p.7 | MIN | B | IMPL | D4 | Integration test + evidence | VERIFIED | EXP-012 (lab container) |  |
| SEC-004 | su/sudo | MDP p.7 | MIN | B | IMPL | D4 | Integration test + evidence | IN_PROGRESS | EXP-011: su between lab accounts verified (root -> user; user without password refused); becoming root via su needs a TTY password prompt and sudo is not configured: guided later |  |
| SEC-005 | Permissions/ACL | MDP p.7 | MIN | B | IMPL | D4 | Integration test + evidence | VERIFIED | EXP-013 (lab container) |  |
| SEC-006 | SELinux modes | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  | SELinux inactive on WSL (verified Phase 0); never equate container checks with host enforcement. |
| SEC-007 | SELinux contexts | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  | SELinux inactive on WSL (verified Phase 0); never equate container checks with host enforcement. |
| SEC-008 | restorecon | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  | SELinux inactive on WSL (verified Phase 0); never equate container checks with host enforcement. |
| SEC-009 | SELinux Booleans | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  | SELinux inactive on WSL (verified Phase 0); never equate container checks with host enforcement. |
| SEC-010 | SELinux port labeling | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  | SELinux inactive on WSL (verified Phase 0); never equate container checks with host enforcement. |
| SEC-011 | SELinux policy violation diagnosis | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  | SELinux inactive on WSL (verified Phase 0); never equate container checks with host enforcement. |
| SEC-012 | Firewalld zones | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  |  |
| SEC-013 | Firewalld default zone | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  |  |
| SEC-014 | Firewalld custom service | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  |  |
| SEC-015 | Firewalld service assignment to zone | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  |  |
| SEC-016 | Firewalld rich rules for network range | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  |  |
| SEC-017 | SSH keys | MDP p.7 | MIN | B | IMPL | D4 | Integration test + evidence | VERIFIED | Hardening 2026-12-09: EXP-033 key-only login plus negative control: an ephemeral unauthorized ed25519 key is refused with no command output (2cfc551); EXP-033 PASS run 20261209T005826Z-6eddc09b in docs/history/hardening/g3_requalification_2026-12-09.txt |  |
| SEC-018 | TLS | MDP p.7 | MIN | B | IMPL | D4 | Integration test + evidence | VERIFIED | EXP-034, EXP-035 (TLS 1.2+ with verified lab certificate) |  |
| SEC-019 | File integrity | MDP p.7 | MIN | A | IMPL | D4 | Integration test + evidence | VERIFIED | EXP-058 |  |
| SEC-020 | Audit events | MDP p.7 | TGT | C | IMPL | D4 | Rocky/Fedora VM evidence (DEMO fallback) | NOT_STARTED |  |  |

### Fault

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| FLT-01 | Stop test web service -> HTTP health restored | MDP p.8 | MIN | B | IMPL | D4 | Recovery contract REC-001..012 evidence | VERIFIED | default Compose lab web service: fault confirmed, detected, recovered, verified; bundle 20261208T121530Z-5fb30527 verified; suite run 20261208T121527Z-76e43568 (linuxforge run --suite day4 with the default lab up: PASS=5, 5/5 bundles verified with separated timings; local, git-ignored; docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py (17), unit/test_fault_operations.py (22), docker/test_fault_scenarios.py (FLT-10), docker/test_default_lab.py (FLT-01) |  |
| FLT-02 | Terminate owned process -> Replacement process responds | MDP p.8 | MIN | A | IMPL | D4 | Recovery contract REC-001..012 evidence | VERIFIED | owned loopback responder: fault confirmed, detected, recovered, verified; bundle 20261208T121527Z-8c3aaa49 verified; suite run 20261208T121527Z-76e43568 (linuxforge run --suite day4 with the default lab up: PASS=5, 5/5 bundles verified with separated timings; local, git-ignored; docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py (17), unit/test_fault_operations.py (22), docker/test_fault_scenarios.py (FLT-10), docker/test_default_lab.py (FLT-01) |  |
| FLT-03 | Bounded CPU load -> Load ends; health restored | MDP p.8 | TGT | B | IMPL | D4 | Recovery contract REC-001..012 evidence | NOT_STARTED |  |  |
| FLT-04 | Bounded memory load -> Memory released; health restored | MDP p.8 | TGT | B | IMPL | D4 | Recovery contract REC-001..012 evidence | NOT_STARTED |  |  |
| FLT-05 | Fill tiny disposable filesystem -> Space reclaimed; write succeeds | MDP p.8 | TGT | B | IMPL | D4 | Recovery contract REC-001..012 evidence | NOT_STARTED |  |  |
| FLT-06 | Alter test permissions -> Expected access restored | MDP p.8 | MIN | A | IMPL | D4 | Recovery contract REC-001..012 evidence | VERIFIED | owned workspace file: fault confirmed, detected, recovered, verified; bundle 20261208T121527Z-976aa380 verified; suite run 20261208T121527Z-76e43568 (linuxforge run --suite day4 with the default lab up: PASS=5, 5/5 bundles verified with separated timings; local, git-ignored; docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py (17), unit/test_fault_operations.py (22), docker/test_fault_scenarios.py (FLT-10), docker/test_default_lab.py (FLT-01) |  |
| FLT-07 | Modify test file -> Original checksum restored | MDP p.8 | MIN | A | IMPL | D4 | Recovery contract REC-001..012 evidence | VERIFIED | owned workspace file: fault confirmed, detected, recovered, verified; bundle 20261208T121527Z-71410e2b verified; suite run 20261208T121527Z-76e43568 (linuxforge run --suite day4 with the default lab up: PASS=5, 5/5 bundles verified with separated timings; local, git-ignored; docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py (17), unit/test_fault_operations.py (22), docker/test_fault_scenarios.py (FLT-10), docker/test_default_lab.py (FLT-01) |  |
| FLT-08 | Delay isolated network -> Latency returns to baseline range | MDP p.8 | STR | B | IMPL | D4 | Recovery contract REC-001..012 evidence | NOT_STARTED |  |  |
| FLT-09 | Interrupt test resolver -> Expected DNS response restored | MDP p.8 | STR | B | IMPL | D4 | Recovery contract REC-001..012 evidence | NOT_STARTED |  |  |
| FLT-10 | Stop owned container -> Container service functional | MDP p.8 | MIN | B | IMPL | D4 | Recovery contract REC-001..012 evidence | VERIFIED | the run's rootless lab container: fault confirmed, detected, recovered, verified; bundle 20261208T121527Z-49dcad3c verified; suite run 20261208T121527Z-76e43568 (linuxforge run --suite day4 with the default lab up: PASS=5, 5/5 bundles verified with separated timings; local, git-ignored; docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py (17), unit/test_fault_operations.py (22), docker/test_fault_scenarios.py (FLT-10), docker/test_default_lab.py (FLT-01) |  |

### Recovery

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| REC-001 | Capture baseline | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: baseline outputs captured before injection (reserved output `baseline`); FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-002 | Establish health | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: health checks on the baseline probe; unhealthy baseline -> ERROR, nothing injected; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-003 | Confirm fault | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: every fault_* operation returns `confirmed`; unconfirmed -> FAIL; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-004 | Detect fault | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: probe polled until a health check fails or a probe error; undetected -> FAIL; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-005 | Time detection | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: detection timing in recovery.json and metrics.csv; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-006 | Invoke recovery | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: recovery action invoked per attempt; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-007 | Time recovery | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: restoration timing in recovery.json and metrics.csv; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-008 | Bound retries | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: max_attempts <= 5, poll interval and detect/restore timeouts bounded by the schema; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-009 | Verify functional restoration | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: health checks pass again after recovery (functional, not restart-only); FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-010 | Check integrity | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: verify steps (checksum, mode, PID differs, file SHA-256 in the container) asserted; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-011 | Restore original test configuration | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: cleanup restores the original test configuration (lab service start, container removal); FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |
| REC-012 | Confirm cleanup | MDP p.8 | MIN | - | IMPL | D4 | Recovery tests (restart alone is not proof) | VERIFIED | core/recovery.py + lifecycle: cleanup verified and timed; failed cleanup -> FAIL; FLT-01/02/06/07/10 PASS (docs/history/day4/g4_verification_2026-12-08.txt); tests/integration/test_recovery_engine.py |  |

### Advanced OS

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| ADV-01 | Docker/Compose: disposable multi-service lab, limits, networking | MDP p.9; SYL p.3 | MIN | B | IMPL | D5 | Integration test + evidence | VERIFIED | default multi-service Compose lab (G3) + limits enforced (EXP-054) + networking (EXP-028/029); docs/history/day5/g5_verification_2026-12-08.txt |  |
| ADV-02 | KVM/QEMU: capability probe + guided VM/emulation demo | MDP p.9; SYL p.3 | TGT | C | DEMO | D5 | Guided demo record | DEMONSTRATED | guided: docs/case_studies/kvm_qemu_guide.md with recorded host evidence (KVM probe, Rocky 9 boot docs/history/day1/rocky_vm_qualification_2026-12-08.txt); not counted as verified |  |
| ADV-03 | VirtualBox/Xen (XE): guide; Type 1/Type 2 comparison | MDP p.9; SYL p.3 | MIN | E | CASE | D5 | Case study document review | DOCUMENTED | case study docs/case_studies/hypervisors_virtualbox_xen.md (internal review only) |  |
| ADV-04 | Namespaces/cgroups: isolation + bounded resources | MDP p.9; SYL p.3 | TGT | B | IMPL | D5 | Integration test + evidence | VERIFIED | namespaces (EXP-053) and bounded cgroup resources (EXP-054) verified; io.max unsupported in rootless mode (R-24) |  |
| ADV-05 | Kubernetes: deployment/service manifests; local run if available | MDP p.9; SYL p.3 | TGT | C | DEMO | D5 | Guided demo record | DOCUMENTED | docs/case_studies/kubernetes_guide.md (manifests, walkthrough); no cluster, nothing run |  |
| ADV-06 | Contiki: RPL, Cooja simulation guide, architecture | MDP p.9; SYL p.3 | MIN | E | CASE | D5 | Case study document review | DOCUMENTED | case study docs/case_studies/contiki.md (internal review only) |  |
| ADV-07 | RIOT: architecture, multithreading, energy efficiency | MDP p.9; SYL p.3 | MIN | E | CASE | D5 | Case study document review | DOCUMENTED | case study docs/case_studies/riot.md (internal review only) |  |
| ADV-08 | FreeRTOS: scheduling, IPC, memory management | MDP p.9; SYL p.3 | MIN | E | CASE | D5 | Case study document review | DOCUMENTED | case study docs/case_studies/freertos.md (internal review only) |  |
| ADV-09 | TinyOS: nesC, event-driven architecture | MDP p.9; SYL p.3 | MIN | E | CASE | D5 | Case study document review | DOCUMENTED | case study docs/case_studies/tinyos.md (internal review only) |  |
| ADV-10 | AWS/Azure/Google Cloud: separate architecture case studies | MDP p.9; SYL p.3 | MIN | E | CASE | D5 | Case study document review | DOCUMENTED | case study docs/case_studies/public_cloud.md (internal review only) |  |
| ADV-11 | OpenStack: components and private-cloud use cases | MDP p.9; SYL p.3 | MIN | E | CASE | D5 | Case study document review | DOCUMENTED | case study docs/case_studies/openstack.md (internal review only) |  |
| ADV-12 | Serverless/multi-tenancy: execution model, OS implications | MDP p.9; SYL p.3 | MIN | E | CASE | D5 | Case study document review | DOCUMENTED | case study docs/case_studies/serverless_multitenancy.md (internal review only) |  |

### Benchmark

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| BENCH-01 | Execution overhead | MDP p.10 | MIN | A | IMPL | D5 | 3 warm-ups + 30 trials; raw CSV preserved | VERIFIED | qualifying campaign 20261208T122721Z-92b1bd71 (3 warm-ups + 30 measured trials, PASS, raw trials.csv): docs/evidence/benchmarks/20261208T122721Z-92b1bd71/; docs/history/day5/g5_verification_2026-12-08.txt (re-run on the gate commit 948811c, also qualifying: 20261208T125625Z-d46ccb0d) |  |
| BENCH-02 | Permission validation | MDP p.10 | STR | A | IMPL | D5 | 3 warm-ups + 30 trials; raw CSV preserved | VERIFIED | qualifying campaign 20261208T122734Z-741653a6 (3 warm-ups + 30 measured trials, PASS, raw trials.csv): docs/evidence/benchmarks/20261208T122734Z-741653a6/; docs/history/day5/g5_verification_2026-12-08.txt |  |
| BENCH-03 | Process recovery | MDP p.10 | MIN | A | IMPL | D5 | 3 warm-ups + 30 trials; raw CSV preserved | VERIFIED | qualifying campaign 20261208T122724Z-af9545b3 (3 warm-ups + 30 measured trials, PASS, raw trials.csv): docs/evidence/benchmarks/20261208T122724Z-af9545b3/; docs/history/day5/g5_verification_2026-12-08.txt (re-run on the gate commit 948811c, also qualifying: 20261208T125628Z-4dee6613) |  |
| BENCH-04 | Apache recovery | MDP p.10 | TGT | B | IMPL | D5 | 3 warm-ups + 30 trials; raw CSV preserved | VERIFIED | qualifying campaign 20261208T122918Z-2cda4439 (3 warm-ups + 30 measured trials, PASS, raw trials.csv): docs/evidence/benchmarks/20261208T122918Z-2cda4439/; docs/history/day5/g5_verification_2026-12-08.txt |  |
| BENCH-05 | Container recovery | MDP p.10 | TGT | B | IMPL | D5 | 3 warm-ups + 30 trials; raw CSV preserved | VERIFIED | qualifying campaign 20261208T122739Z-8dadae67 (3 warm-ups + 30 measured trials, PASS, raw trials.csv): docs/evidence/benchmarks/20261208T122739Z-8dadae67/; docs/history/day5/g5_verification_2026-12-08.txt |  |
| BENCH-06 | File restoration | MDP p.10 | MIN | A | IMPL | D5 | 3 warm-ups + 30 trials; raw CSV preserved | VERIFIED | qualifying campaign 20261208T122730Z-17df5f37 (3 warm-ups + 30 measured trials, PASS, raw trials.csv): docs/evidence/benchmarks/20261208T122730Z-17df5f37/; docs/history/day5/g5_verification_2026-12-08.txt (re-run on the gate commit 948811c, also qualifying: 20261208T125635Z-b71a57d9) |  |
| BENCH-07 | Network detection | MDP p.10 | STR | B | IMPL | D5 | 3 warm-ups + 30 trials; raw CSV preserved | NOT_STARTED | needs FLT-08/09 (not implemented); listed as planned by `linuxforge benchmark --list` |  |
| BENCH-08 | Report generation | MDP p.10 | STR | A | IMPL | D5 | 3 warm-ups + 30 trials; raw CSV preserved | VERIFIED | qualifying campaign 20261208T122738Z-0b5b7319 (3 warm-ups + 30 measured trials, PASS, raw trials.csv): docs/evidence/benchmarks/20261208T122738Z-0b5b7319/; docs/history/day5/g5_verification_2026-12-08.txt |  |

### Benchmark method

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| BM-01 | Record OS, hardware, dependency versions, configuration and commit | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | campaign.json 'environment': OS, kernel, CPU model, logical CPUs, RAM, WSL, Python, dependency versions, LinuxForge version + git commit/dirty, Docker mode, target definition SHA-256; tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-02 | Three warm-ups before measurement | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | 3 warm-ups recorded in trials.csv, excluded from summary; tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-03 | 30 measured trials per supported campaign | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | 30 measured trials per campaign; fewer is reported as not qualifying; tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-04 | Preserve all trials including failures | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | every trial kept incl. failures and reasons (test_failed_trials_are_kept...); tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-05 | Monotonic elapsed timing | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | time.monotonic_ns() for all elapsed times; tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-06 | Report median, min/max and P95; never headline P99 from 30 observations | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | median/min/max/P95 nearest rank; P99 refused below 100 observations (test); tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-07 | Record fault confirmation, detection, verified restoration and cleanup times separately | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | confirmation/detection/restoration/cleanup separate columns (BENCH-02..06); tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-08 | Downtime reported as observed interval limited by probe resolution | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | downtime = detection + restoration with the probe poll interval stated (downtime_resolution_seconds); tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-09 | CPU usage and resident memory measured with stated method | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | getrusage CPU (self, children) and ru_maxrss with the method and its caveats stated; tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |
| BM-10 | No extrapolation to production systems | MDP p.10 | MIN | - | IMPL | D5 | Benchmark report review | VERIFIED | 'limitations' in every campaign.json and report.html: this host only, no extrapolation; tests/unit/test_benchmark.py; benchmarking/campaign.py; campaign.json 'method' in docs/evidence/benchmarks/*/ |  |

### Evidence

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| EVD-001 | Unique run IDs | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | tests/integration/test_lifecycle.py::test_run_ids_are_unique |  |
| EVD-002 | UTC timestamps | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | result.json/manifest.json UTC timestamps; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| EVD-003 | Environment record | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | environment.json (redacted) in every bundle; tests/integration/test_lifecycle.py |  |
| EVD-004 | Experiment revision | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | tests/integration/test_day1_experiments.py (definition_sha256) |  |
| EVD-005 | Git commit | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | tests/integration/test_day1_experiments.py (git_commit; null + reason for wheel installs) |  |
| EVD-006 | Raw output (redacted for publication) | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | tests/integration/test_lifecycle.py::test_evidence_is_redacted |  |
| EVD-007 | Assertions | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | assertions.json; tests/integration/test_day1_experiments.py |  |
| EVD-008 | Benchmarks | MDP p.10 | MIN | - | IMPL | D5 | Unit tests + verify-evidence | VERIFIED | benchmark campaign directories written and verified like bundles (kind 'campaign'); tests/unit/test_benchmark.py; docs/history/day5/g5_verification_2026-12-08.txt |  |
| EVD-009 | Recovery record | MDP p.10 | MIN | - | IMPL | D5 | Unit tests + verify-evidence | VERIFIED | recovery.json (phases, timings, attempts, cleanup) in every FLT bundle; recovery.<timing> rows in metrics.csv; docs/history/day4/g4_verification_2026-12-08.txt; tests/cli/test_cli.py |  |
| EVD-010 | Cleanup record | MDP p.10 | MIN | - | IMPL | D5 | Unit tests + verify-evidence | VERIFIED | cleanup.json in every bundle (steps, problems, workspace, Docker resources, verified) since Day 1; rendered in report.html; tests/integration/test_lifecycle.py (status corrected Day 5) |  |
| EVD-011 | JSON/CSV/HTML formats | MDP p.10 | MIN | - | IMPL | D5 | Unit tests + verify-evidence | VERIFIED | JSON (result/assertions/recovery/cleanup/environment), CSV (metrics, trials, summary) and HTML (report.html in every new bundle and campaign); tests/security/test_report_escaping.py |  |
| EVD-012 | SHA256SUMS checksums | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | tests/security/test_evidence_tamper.py |  |
| EVD-013 | Evidence verification command | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | tests/security/test_evidence_tamper.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| EVD-014 | Missing evidence recorded explicitly | MDP p.10 | MIN | - | IMPL | D1 | Unit tests + verify-evidence | VERIFIED | manifest.json 'missing' (report.html with reason); tests/integration/test_lifecycle.py |  |
| EVD-015 | HTML viewer escapes all untrusted content (offline, no server) | MDP p.10 | MIN | - | IMPL | D5 | Unit tests + verify-evidence | VERIFIED | evidence/report.py: Jinja2 autoescape, CSP default-src 'none', no script/external resource; hostile-content audit tests in tests/security/test_report_escaping.py; docs/history/day5/g5_verification_2026-12-08.txt |  |

### Experiment

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| EXP-001 | Linux distribution detection | MDP p.11-12 | MIN | A | IMPL | D1 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T122618Z-65158834 verified (local, git-ignored); docs/history/day1/clean_install_demo_2026-12-08_r3.txt | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-002 | Kernel and architecture inspection | MDP p.11-12 | MIN | A | IMPL | D1 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T122618Z-5545ce39 verified (local, git-ignored); docs/history/day1/clean_install_demo_2026-12-08_r3.txt | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-003 | Open-source package inventory | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T093951Z-8289aaa0 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/opensource/ |
| EXP-004 | Environment variables | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T093951Z-0d1f7ac0 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-005 | Directory structure | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T093951Z-e26aaa88 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/filesystem/ |
| EXP-006 | File lifecycle operations | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T093951Z-953bfd6c verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/filesystem/ |
| EXP-007 | Hard and symbolic links | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T093951Z-55c0ca6e verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/filesystem/ |
| EXP-008 | File search and filtering | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T093951Z-5bc567d8 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/filesystem/ |
| EXP-009 | File permissions | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS in owned workspace, bundle 20261208T122619Z-9376010e verified (local, git-ignored); docs/history/day1/clean_install_demo_2026-12-08_r3.txt; delivered on Day 1 per DAY_01 plan step 13 | plan_env=Native / Docker; fallback=B; dir=experiments/filesystem/ |
| EXP-010 | File ownership | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T093951Z-253a82dc verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/filesystem/; chgrp to own groups is class A; chown to another user runs in Docker (B). |
| EXP-011 | User and group lifecycle | MDP p.11-12 | MIN | B | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | rootless lab container PASS, bundle 20261208T093951Z-54bc7ce1 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/docker/test_day2_lab_experiments.py | plan_env=Docker; fallback=C; dir=experiments/system/ |
| EXP-012 | Account locking | MDP p.11-12 | MIN | B | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | rootless lab container PASS, bundle 20261208T093958Z-f5bb8382 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/docker/test_day2_lab_experiments.py | plan_env=Docker; fallback=C; dir=experiments/system/ |
| EXP-013 | File ACLs | MDP p.11-12 | MIN | B | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | rootless lab container PASS, bundle 20261208T094003Z-a3e5677b verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/docker/test_day2_lab_experiments.py | plan_env=Docker; fallback=C; dir=experiments/filesystem/ |
| EXP-014 | Default permissions / umask | MDP p.11-12 | MIN | B | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | rootless lab container PASS, bundle 20261208T094010Z-f6945a24 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/docker/test_day2_lab_experiments.py | plan_env=Docker; fallback=A; dir=experiments/filesystem/; umask is per-process; class A in owned workspace is also safe (PCR-03). |
| EXP-015 | Process creation and termination | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094013Z-cba4de13 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-016 | Process priority | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094013Z-a019c453 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-017 | Foreground and background jobs | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094013Z-0d5f6ad4 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-018 | CPU and memory inspection | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094014Z-07dc351e verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-019 | Device discovery | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094015Z-a8467831 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-020 | Disk usage | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094016Z-45cdad59 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-021 | Virtual disk partitioning | MDP p.11-12 | STR | C | IMPL | D2 | VM run evidence, else guided DEMO (not counted as verified) | BLOCKED | class C destructive storage in the Rocky VM: needs owner authorization and the VM storage backend; safety gate implemented (safety/storage.py); procedure draft docs/vm-storage-guide.md | plan_env=Disposable VM / guided; fallback=D; dir=experiments/filesystem/ |
| EXP-022 | Filesystem creation and mounting | MDP p.11-12 | TGT | C | IMPL | D2 | VM run evidence, else guided DEMO (not counted as verified) | BLOCKED | class C destructive storage in the Rocky VM: needs owner authorization and the VM storage backend; safety gate implemented (safety/storage.py); procedure draft docs/vm-storage-guide.md | plan_env=Disposable VM / guided; fallback=D; dir=experiments/filesystem/ |
| EXP-023 | Swap management | MDP p.11-12 | STR | C | IMPL | D2 | VM run evidence, else guided DEMO (not counted as verified) | BLOCKED | class C destructive storage in the Rocky VM: needs owner authorization and the VM storage backend; safety gate implemented (safety/storage.py); procedure draft docs/vm-storage-guide.md | plan_env=Disposable VM / guided; fallback=D; dir=experiments/filesystem/ |
| EXP-024 | LVM verification | MDP p.11-12 | TGT | C | IMPL | D2 | VM run evidence, else guided DEMO (not counted as verified) | BLOCKED | class C destructive storage in the Rocky VM: needs owner authorization and the VM storage backend; safety gate implemented (safety/storage.py); procedure draft docs/vm-storage-guide.md | plan_env=Disposable VM / guided; fallback=D; dir=experiments/filesystem/ |
| EXP-025 | RAID verification | MDP p.11-12 | STR | C | IMPL | D2 | VM run evidence, else guided DEMO (not counted as verified) | BLOCKED | class C destructive storage in the Rocky VM: needs owner authorization and the VM storage backend; safety gate implemented (safety/storage.py); procedure draft docs/vm-storage-guide.md | plan_env=Disposable VM / guided; fallback=D; dir=experiments/filesystem/ |
| EXP-026 | LUKS encryption | MDP p.11-12 | STR | C | IMPL | D2 | VM run evidence, else guided DEMO (not counted as verified) | BLOCKED | class C destructive storage in the Rocky VM: needs owner authorization and the VM storage backend; safety gate implemented (safety/storage.py); procedure draft docs/vm-storage-guide.md | plan_env=Disposable VM / guided; fallback=D; dir=experiments/filesystem/ |
| EXP-027 | Network interfaces and IP configuration | MDP p.11-12 | STR | C | IMPL | D3 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/network/; PCR-01 candidate: unprivileged user+net namespace (class A). |
| EXP-028 | TCP/IP connectivity | MDP p.11-12 | MIN | B | IMPL | D3 | Executed run with PASS + evidence bundle | VERIFIED | default Compose lab PASS, bundle 20261208T114013Z-79046ec6 verified; suite run 20261208T114013Z-24a8159a (linuxforge run --suite day3 in the default Compose lab: PASS=5, 5/5 bundles verified; local, git-ignored; docs/history/day3/g3_verification_2026-12-08.txt); tests/docker/test_default_lab.py (up -> experiments -> down, twice from clean state) | plan_env=Docker; fallback=-; dir=experiments/network/ |
| EXP-029 | DNS resolution | MDP p.11-12 | MIN | B | IMPL | D3 | Executed run with PASS + evidence bundle | VERIFIED | default Compose lab PASS, bundle 20261208T114015Z-314eb4bf verified; suite run 20261208T114013Z-24a8159a (linuxforge run --suite day3 in the default Compose lab: PASS=5, 5/5 bundles verified; local, git-ignored; docs/history/day3/g3_verification_2026-12-08.txt); tests/docker/test_default_lab.py (up -> experiments -> down, twice from clean state) | plan_env=Docker; fallback=-; dir=experiments/network/ |
| EXP-030 | DHCP assignment | MDP p.11-12 | STR | C | IMPL | D3 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/network/; PCR-02 candidate: dnsmasq on internal Docker network with no external route. |
| EXP-031 | Linux bridge | MDP p.11-12 | STR | C | IMPL | D3 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/network/; PCR-01 candidate: bridge inside unprivileged user+net namespace. |
| EXP-032 | Linux packet forwarding | MDP p.11-12 | STR | C | IMPL | D3 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/network/; PCR-01 candidate: forwarding inside unprivileged user+net namespace. |
| EXP-033 | SSH connectivity | MDP p.11-12 | MIN | B | IMPL | D3 | Executed run with PASS + evidence bundle | VERIFIED | default Compose lab PASS, bundle 20261208T114017Z-510a5cb1 verified; suite run 20261208T114013Z-24a8159a (linuxforge run --suite day3 in the default Compose lab: PASS=5, 5/5 bundles verified; local, git-ignored; docs/history/day3/g3_verification_2026-12-08.txt); tests/docker/test_default_lab.py (up -> experiments -> down, twice from clean state) | plan_env=Docker; fallback=-; dir=experiments/network/ |
| EXP-034 | Apache HTTP | MDP p.11-12 | MIN | B | IMPL | D3 | Executed run with PASS + evidence bundle | VERIFIED | default Compose lab PASS, bundle 20261208T114019Z-f7ed57f1 verified; suite run 20261208T114013Z-24a8159a (linuxforge run --suite day3 in the default Compose lab: PASS=5, 5/5 bundles verified; local, git-ignored; docs/history/day3/g3_verification_2026-12-08.txt); tests/docker/test_default_lab.py (up -> experiments -> down, twice from clean state) | plan_env=Docker; fallback=-; dir=experiments/services/ |
| EXP-035 | LAMP over HTTPS | MDP p.11-12 | MIN | B | IMPL | D3 | Executed run with PASS + evidence bundle | VERIFIED | default Compose lab PASS, bundle 20261208T114020Z-d8884cff verified; suite run 20261208T114013Z-24a8159a (linuxforge run --suite day3 in the default Compose lab: PASS=5, 5/5 bundles verified; local, git-ignored; docs/history/day3/g3_verification_2026-12-08.txt); tests/docker/test_default_lab.py (up -> experiments -> down, twice from clean state) | plan_env=Docker; fallback=-; dir=experiments/services/ |
| EXP-036 | NFS sharing | MDP p.11-12 | STR | C | IMPL | D3 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/services/ |
| EXP-037 | Samba sharing | MDP p.11-12 | TGT | B | IMPL | D3 | Executed run with PASS + evidence bundle | NOT_STARTED |  | plan_env=Docker; fallback=-; dir=experiments/services/ |
| EXP-038 | FTP transfer | MDP p.11-12 | TGT | B | IMPL | D3 | Executed run with PASS + evidence bundle | NOT_STARTED |  | plan_env=Docker; fallback=-; dir=experiments/services/ |
| EXP-039 | TFTP transfer | MDP p.11-12 | TGT | B | IMPL | D3 | Executed run with PASS + evidence bundle | NOT_STARTED |  | plan_env=Docker; fallback=-; dir=experiments/services/ |
| EXP-040 | Squid proxy | MDP p.11-12 | TGT | B | IMPL | D3 | Executed run with PASS + evidence bundle | NOT_STARTED |  | plan_env=Docker; fallback=-; dir=experiments/services/ |
| EXP-041 | Local SMTP | MDP p.11-12 | TGT | B | IMPL | D3 | Executed run with PASS + evidence bundle | NOT_STARTED |  | plan_env=Docker; fallback=-; dir=experiments/services/ |
| EXP-042 | TELNET comparison | MDP p.11-12 | TGT | B | IMPL | D3 | Executed run with PASS + evidence bundle | NOT_STARTED |  | plan_env=Docker; fallback=-; dir=experiments/services/ |
| EXP-043 | Bash control structures | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094016Z-52e0dd78 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/bash/ |
| EXP-044 | Bash arguments and variables | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094016Z-70933dce verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/bash/ |
| EXP-045 | AWK processing | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094016Z-77185c14 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/bash/ |
| EXP-046 | Scientific calculator | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094016Z-97c7545e verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/bash/ |
| EXP-047 | Cron scheduling | MDP p.11-12 | TGT | B | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | rootless lab container PASS, bundle 20261208T094016Z-f8f896f0 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/docker/test_day2_lab_experiments.py | plan_env=Docker; fallback=-; dir=experiments/bash/ |
| EXP-048 | Backup and restore | MDP p.11-12 | TGT | B | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094104Z-7eb41973 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Docker; fallback=A; dir=experiments/bash/ |
| EXP-049 | SELinux contexts and Booleans | MDP p.11-12 | TGT | C | IMPL | D4 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/security/ |
| EXP-050 | SELinux port policy | MDP p.11-12 | TGT | C | IMPL | D4 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/security/ |
| EXP-051 | Firewalld zones and services | MDP p.11-12 | TGT | C | IMPL | D4 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/security/ |
| EXP-052 | Firewalld rich rules | MDP p.11-12 | STR | C | IMPL | D4 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/security/ |
| EXP-053 | Docker deployment | MDP p.11-12 | TGT | B | IMPL | D5 | Executed run with PASS + evidence bundle | VERIFIED | run container deployment: 7 namespaces isolated, loopback only, init PID 1, capabilities below the host bounding set; bundle 20261208T125641Z-3305ba8d verified (suite run 20261208T125641Z-a88e9953, docs/history/day5/g5_verification_2026-12-08.txt); tests/docker/test_virtualization.py | plan_env=Docker; fallback=-; dir=experiments/virtualization/ |
| EXP-054 | Docker resource limits | MDP p.11-12 | TGT | B | IMPL | D5 | Executed run with PASS + evidence bundle | VERIFIED | cgroup v2 limits read back and enforced: forks refused below pids.max 128, 256 MiB allocation OOM-killed (exit 137) under memory.max 128 MiB, container survives; bundle 20261208T125644Z-ba365f8f verified (docs/history/day5/g5_verification_2026-12-08.txt); tests/docker/test_virtualization.py | plan_env=Docker; fallback=-; dir=experiments/virtualization/ |
| EXP-055 | Network namespace isolation | MDP p.11-12 | STR | C | IMPL | D5 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/virtualization/; PCR-01 candidate: unprivileged user+net namespace verified working in Phase 0. |
| EXP-056 | VM isolation | MDP p.11-12 | STR | C | IMPL | D5 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/virtualization/ |
| EXP-057 | Kubernetes deployment | MDP p.11-12 | STR | C | IMPL | D5 | VM run evidence, else guided DEMO (not counted as verified) | NOT_STARTED |  | plan_env=Disposable VM / guided; fallback=D; dir=experiments/virtualization/; kind/minikube not installed; manifests + guided run unless approved. |
| EXP-058 | File integrity verification | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094104Z-acaabd48 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/security/ |
| EXP-059 | System health reporting | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094104Z-6cf85ea6 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |
| EXP-060 | Evidence generation and verification | MDP p.11-12 | MIN | A | IMPL | D2 | Executed run with PASS + evidence bundle | VERIFIED | native PASS, bundle 20261208T094104Z-da724004 verified; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt); tests/integration/test_day2_experiments.py | plan_env=Native / Docker; fallback=B; dir=experiments/system/ |

### CLI

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| CLI-01 | linuxforge --help | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| CLI-02 | linuxforge --version | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| CLI-03 | linuxforge doctor | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| CLI-04 | linuxforge list | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| CLI-05 | linuxforge inspect EXP-ID | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| CLI-06 | linuxforge lab up | MDP p.13 | MIN | - | IMPL | D3 | CLI test (CliRunner) + manual run | VERIFIED | tests/docker/test_default_lab.py; docs/history/day3/g3_verification_2026-12-08.txt (lab up twice from clean state; CLI --json) |  |
| CLI-07 | linuxforge run EXP-ID | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| CLI-08 | linuxforge run --suite NAME | MDP p.13 | MIN | - | IMPL | D2 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; unit/test_history_suites.py; suite run 20261208T093951Z-d62a1240 (linuxforge run --suite day2: PASS=26, 26/26 bundles verified; local, git-ignored; docs/history/day2/g2_verification_2026-12-08.txt) |  |
| CLI-09 | linuxforge run --all | MDP p.13 | MIN | - | IMPL | D2 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; unit/test_history_suites.py (run --all) |  |
| CLI-10 | linuxforge run EXP-ID --dry-run | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py::test_dry_run_exit_0_and_writes_nothing |  |
| CLI-11 | linuxforge fault FLT-ID | MDP p.13 | MIN | - | IMPL | D4 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py (fault --list/--json/--dry-run/run, usage errors); docs/history/day4/g4_verification_2026-12-08.txt |  |
| CLI-12 | linuxforge benchmark BENCH-ID --repeat N | MDP p.13 | MIN | - | IMPL | D5 | CLI test (CliRunner) + manual run | VERIFIED | tests/unit/test_benchmark.py::test_benchmark_cli; campaigns in docs/history/day5/g5_verification_2026-12-08.txt |  |
| CLI-13 | linuxforge history | MDP p.13 | MIN | - | IMPL | D2 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; unit/test_history_suites.py; history --suite-run queries in docs/history/day2/g2_verification_2026-12-08.txt and docs/history/day3/g3_verification_2026-12-08.txt (implemented Day 2, status corrected Day 3) |  |
| CLI-14 | linuxforge report --format html | MDP p.13 | MIN | - | IMPL | D5 | CLI test (CliRunner) + manual run | VERIFIED | tests/security/test_report_escaping.py (report command html/json, refusals, tampered bundle); docs/history/day5/g5_verification_2026-12-08.txt |  |
| CLI-15 | linuxforge coverage | MDP p.13 | MIN | - | IMPL | D5 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py (coverage counts only intact, current PASS evidence); docs/history/day5/g5_verification_2026-12-08.txt |  |
| CLI-16 | linuxforge verify-evidence PATH | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; security/test_evidence_tamper.py |  |
| CLI-17 | linuxforge cleanup | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py::test_cleanup_only_owned_workspaces; docker cleanup tests |  |
| CLI-18 | linuxforge lab down | MDP p.13 | MIN | - | IMPL | D3 | CLI test (CliRunner) + manual run | VERIFIED | tests/docker/test_default_lab.py; docs/history/day3/g3_verification_2026-12-08.txt (lab down verified by label, no residue) |  |
| CLI-19 | Stable documented exit codes | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py; src/linuxforge/core/status.py (ADR-10) |  |
| CLI-20 | Machine-readable output (--json) | MDP p.13 | MIN | - | IMPL | D1 | CLI test (CliRunner) + manual run | VERIFIED | tests/cli/test_cli.py (--json on list, inspect, run, verify-evidence, doctor, cleanup) |  |

### Packaging

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| PKG-01 | Repository layout per master plan section 11 | MDP p.3,14 | MIN | - | IMPL | D1 | Review | IN_PROGRESS | MDP p.14 layout grows as real files arrive (no empty scaffolding); handlers in src/linuxforge/operations/<domain>.py, evidence in evidence/ (docs/architecture.md section 7 note); final layout review Day 6 |  |
| PKG-02 | Build wheel and source distribution | MDP p.3,14 | MIN | - | IMPL | D6 | Review | VERIFIED | python -m build: wheel + sdist; docs/history/day1/clean_install_demo_2026-12-08_r3.txt |  |
| PKG-03 | Package default experiment definitions and report assets | MDP p.3,14 | MIN | - | IMPL | D6 | Review | VERIFIED | Day 6 2026-12-09: wheel carries every experiments/*.yaml (catalogue + suites), the 27 Bash lab scripts and compose.yaml (none missing); reports are rendered from package code; docs/history/day6/g6_verification_2026-12-09_r2.txt |  |
| PKG-04 | Pin tested dependencies (requirements.lock) | MDP p.3,14 | MIN | - | IMPL | D6 | Review | VERIFIED | requirements.lock + wheel installed and tested on CPython 3.12.16, 3.13.18, 3.14.4: scripts/python_compat.sh; docs/history/day1/python_compat_2026-12-08.txt |  |
| PKG-05 | Document prerequisites and supported platforms | MDP p.3,14 | MIN | - | IMPL | D6 | Review | DONE | Day 6 2026-12-09: README 'Supported platforms and prerequisites' (one verified host; requirements table) |  |
| PKG-06 | Verify clean installation in fresh venv | MDP p.3,14 | MIN | - | IMPL | D6 | Clean-install test | VERIFIED | Day 6 2026-12-09: wheel installed with the pinned set on CPython 3.12.16/3.13.18/3.14.4, 1065 non-Docker tests pass against the installed package, EXP-001/002/009 run + verified outside the checkout; sdist install runs EXP-002 + verify (docs/history/day6/g6_verification_2026-12-09_r2.txt) |  |
| PKG-07 | No claim that all Linux distributions are supported | MDP p.3,14 | MIN | - | IMPL | D6 | Review | DONE | Day 6 2026-12-09: README and docs/limitations.md: no claim that other distributions are supported |  |
| PKG-08 | Run artifacts, credentials, disk images kept out of Git | MDP p.3,14 | MIN | - | IMPL | D6 | Review | DONE | .gitignore; LICENSE (sha256 cfc7749b...) |  |
| PKG-09 | Apache-2.0 license | MDP p.3,14 | MIN | - | IMPL | D1 | Review | DONE | .gitignore; LICENSE (sha256 cfc7749b...) |  |
| PKG-10 | README, ARCHITECTURE, SECURITY, CONTRIBUTING, LIMITATIONS, CHANGELOG, RELEASE_NOTES | MDP p.3,14 | MIN | - | IMPL | D6 | Review | DONE | Day 7 2026-12-09: README, ARCHITECTURE, SECURITY, CONTRIBUTING, LIMITATIONS, CHANGELOG, RELEASE_NOTES |  |
| PKG-11 | pyproject.toml, requirements.lock, compose.yaml, Makefile | MDP p.3,14 | MIN | - | IMPL | D1 | Review | VERIFIED | pyproject.toml, requirements.lock, Makefile (lab-images), laboratories/compose.yaml (packaged in the wheel; wheel lab up/run/down in docs/history/day3/g3_verification_2026-12-08.txt); tests/security/test_lab_compose.py |  |

### Testing

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| TST-01 | Unit tests (stretch 50) | MDP p.17 | MIN | - | IMPL | D1 | pytest report / CI log | VERIFIED | Hardening 2026-12-09: 414 unit-marked cases (1102 collected in total) |  |
| TST-02 | Integration tests (stretch 30) | MDP p.17 | MIN | - | IMPL | D2 | pytest report / CI log | VERIFIED | Hardening 2026-12-09: 255 integration-marked cases (stretch 30) |  |
| TST-03 | Security tests (stretch 25) | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | VERIFIED | Hardening 2026-12-09: 438 security-marked cases (stretch 25) |  |
| TST-04 | Recovery tests (stretch 20) | MDP p.17 | MIN | - | IMPL | D4 | pytest report / CI log | VERIFIED | Day 4 2026-12-08: 40 recovery cases: 17 engine (integration/test_recovery_engine.py), 22 fault operations (unit/test_fault_operations.py), 1 docker FLT-10 (stretch 20) |  |
| TST-05 | Regression tests (stretch 15) | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | VERIFIED | Hardening 2026-12-09: 112 regression-marked cases (stretch 15): every HRD/DEF regression test named in docs/traceability/DEFECT_CLOSURE_MATRIX.csv carries the marker |  |
| TST-06 | Packaging/CLI tests (stretch 10) | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | VERIFIED | Hardening 2026-12-09: 49 cli-marked cases (stretch 10) |  |
| TST-07 | Total meaningful tests: min 70 / target 120 / stretch 150+ | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | VERIFIED | Day 7 2026-12-09: make check on 97f8e59 (1.0.0rc1): 1103 collected / 1103 passed / 0 failed / 0 skipped; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| TST-08 | Report real collected/executed/pass/fail/skip counts | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | VERIFIED | Day 6 2026-12-09: JUnit totals executed 1102 / passed 1102 / failed 0 / errors 0 / skipped 0, plus per-marker collected counts (scripts/g6_verify.sh; docs/history/day6/g6_verification_2026-12-09_r2.txt) |  |
| TST-09 | Failed recovery and failed cleanup can never PASS | MDP p.17 | MIN | - | IMPL | D4 | pytest report / CI log | VERIFIED | tests/integration/test_recovery_engine.py::test_recovery_failure_is_fail_and_cleanup_still_restores and ::test_cleanup_failure_is_fail_even_after_recovery; docs/history/day4/g4_verification_2026-12-08.txt |  |
| TST-10 | Interrupted runs and repeatability tested | MDP p.17 | MIN | - | IMPL | D4 | pytest report / CI log | VERIFIED | tests/integration/test_recovery_engine.py::test_interrupt_during_detection_is_error_and_cleanup_restores; repeatability: suite faults run 3x in docs/history/day4/g4_verification_2026-12-08.txt |  |
| TST-11 | GitHub Actions CI workflow (unit, supported integration, ShellCheck, lint, deps, Docker smoke, docs/traceability, package) | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | IMPLEMENTED | .github/workflows/ci.yml - NOT RUN on hosted runners (push not approved); its steps run locally by `make ci` (PASS in docs/history/day6/g6_verification_2026-12-09_r2.txt) | CI results require a push; needs separate approval (see PHASE_0_FINAL_REPORT). |
| TST-12 | Privileged VM tests reported separately | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | VERIFIED | Day 6 2026-12-09: vm marker reported on its own line (0 tests in 1.0; the Rocky VM is boot-qualified separately: docs/history/day1/rocky_vm_qualification_2026-12-08.txt); docs/history/day6/g6_verification_2026-12-09_r2.txt |  |
| TST-13 | Preserve CI logs and coverage reports | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | VERIFIED | Day 6 2026-12-09: local CI logs kept (docs/history/day6/ci_local_2026-12-09.txt, ..._r2.txt) and coverage summaries (docs/history/hardening/coverage_2026-12-09.json); hosted CI logs do not exist (not run) |  |
| TST-14 | Unsupported CI jobs never marked passed | MDP p.17 | MIN | - | IMPL | D6 | pytest report / CI log | VERIFIED | Day 6 2026-12-09: make ci deselects Docker/VM tests and the record reports them as '37 deselected (not passed)'; hosted CI recorded as NOT RUN; docs/history/day6/g6_verification_2026-12-09_r2.txt |  |

### Negative test

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| NEG-01 | Unknown operations rejected | MDP p.17 | MIN | - | IMPL | D1 | Negative test must fail closed | VERIFIED | tests/unit/test_yaml_and_schema.py; security/test_allowlist.py |  |
| NEG-02 | Malformed YAML rejected | MDP p.17 | MIN | - | IMPL | D1 | Negative test must fail closed | VERIFIED | tests/unit/test_yaml_and_schema.py |  |
| NEG-03 | Path traversal rejected | MDP p.17 | MIN | - | IMPL | D1 | Negative test must fail closed | VERIFIED | tests/unit/test_workspace_guards.py; security/test_evidence_tamper.py |  |
| NEG-04 | Symlink escapes rejected | MDP p.17 | MIN | - | IMPL | D6 | Negative test must fail closed | VERIFIED | tests/unit/test_workspace_guards.py; security/test_evidence_tamper.py; catalogue tests |  |
| NEG-05 | Arbitrary host process termination rejected | MDP p.17 | MIN | - | IMPL | D6 | Negative test must fail closed | VERIFIED | tests/security/test_allowlist.py; unit/test_executor.py (ledger-only signalling) |  |
| NEG-06 | Physical disk targets rejected | MDP p.17 | MIN | - | IMPL | D6 | Negative test must fail closed | VERIFIED | tests/security/test_storage_guard.py (definitions naming /dev/sd*, /dev/nvme*, /mnt/c rejected at load; disks resolved by serial and size only); unit/test_workspace_guards.py |  |
| NEG-07 | Unbounded workloads rejected | MDP p.17 | MIN | - | IMPL | D6 | Negative test must fail closed | VERIFIED | tests/unit/test_executor.py; docker/test_docker_enforcement.py |  |
| NEG-08 | Unapproved privileges rejected | MDP p.17 | MIN | - | IMPL | D6 | Negative test must fail closed | VERIFIED | tests/cli/test_cli.py::test_root_refused; integration/test_lifecycle.py::test_root_is_blocked |  |
| NEG-09 | Command interpolation impossible | MDP p.17 | MIN | - | IMPL | D1 | Negative test must fail closed | VERIFIED | tests/unit/test_system_operations.py; security/test_allowlist.py (no shell=, eval, os.system) |  |
| NEG-10 | Secret leakage prevented | MDP p.17 | MIN | - | IMPL | D6 | Negative test must fail closed | VERIFIED | tests/unit/test_workspace_guards.py::test_redactor; integration/test_lifecycle.py |  |
| NEG-11 | Missing cleanup detected | MDP p.17 | MIN | - | IMPL | D6 | Negative test must fail closed | VERIFIED | tests/integration/test_lifecycle.py::test_cleanup_leftovers_force_fail |  |

### Safety

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| SAFE-01 | CLI runs unprivileged; native backend inspection-only except owned temporary workspace | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | tests/cli/test_cli.py::test_root_refused; security/test_allowlist.py |  |
| SAFE-02 | No arbitrary shell from YAML; registered handlers; validated args; bounded subprocesses and output | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | tests/security/test_allowlist.py; unit/test_executor.py |  |
| SAFE-03 | Docker: only project-owned labeled resources; no host PID/net namespace, privileged containers, socket or broad host mounts | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | tests/security/test_lab_compose.py (cap_drop ALL, no privileged/host namespaces/mounts/socket, labels, limits); docker/test_default_lab.py; docker/* (run containers); D3-DEF-001 fixed |  |
| SAFE-04 | Never change host bootloader, accounts, firewall, routing, disks or system services | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | IMPLEMENTED | no registered operation touches host bootloader/accounts/firewall/routing/disks; tests/security/test_allowlist.py; campaign-wide rule, re-reviewed at G6 |  |
| SAFE-05 | Resource caps, bounded timeouts and scoped network isolation | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | tests/unit/test_executor.py; docker/test_docker_enforcement.py |  |
| SAFE-06 | Legacy protocols use disposable accounts/data; never exposed to public, home or campus networks | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | NOT_STARTED | applies when legacy-protocol services exist (EXP-037..042, not implemented on Day 3) |  |
| SAFE-07 | Clean only owned resources; never global Docker prune or kill arbitrary processes | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | tests/unit/test_workspace_guards.py; docker/test_docker_smoke.py (label-scoped, no prune) |  |
| SAFE-08 | Preserve failure and cleanup evidence | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | tests/integration/test_lifecycle.py (FAIL/ERROR/BLOCKED runs keep bundles; cleanup.json) |  |
| SAFE-09 | Redact secrets; escape HTML; verify checksum manifests; publish no private host details | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | Hardening 2026-12-09: redaction incl. host IPv6/MAC (HRD-012), strict manifest JSON and record agreement (HRD-008..011), HTML autoescape + CSP, inert terminal output (HRD-025); tests/security/test_report_escaping.py, test_evidence_tamper.py, test_evidence_verify_paths.py; G3 leak scan 0 in docs/history/hardening/g3_requalification_2026-12-09.txt |  |
| SAFE-10 | Educational software; not production-ready or a hardened sandbox | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | DONE | Day 6 2026-12-09: stated in README, SECURITY.md and docs/limitations.md |  |
| SAFE-11 | Never target physical drives, Windows partitions or unspecified devices | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | tests/security/test_storage_guard.py; unit/test_workspace_guards.py::test_dangerous_targets |  |
| SAFE-12 | Stop if ownership/isolation unproven, external impact possible, or cleanup failed unsafely | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | Hardening 2026-12-09: refusals tested: missing capability -> BLOCKED before execution, unverified cleanup -> FAIL, unproven stale-workspace ownership left in place (HRD-004), unlabelled containers never removed; tests/integration/test_lifecycle.py, unit/test_workspace_guards.py, unit/test_docker_backend_paths.py |  |
| SAFE-13 | Human approval before privileged VM setup, system installation, publication or destructive lab operation | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | IMPLEMENTED | owner approvals A3-A5 recorded in docs/history/development/PROGRESS_TRACKER.md before VM/Docker work |  |
| SAFE-14 | Local CA or explicit trust; never silently disable TLS verification | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | VERIFIED | clients.lab_tls_context (no default store, CERT_REQUIRED, check_hostname); EXP-034/035; tests/unit/test_lab_package.py |  |
| SAFE-15 | No push, publish, release or account change without explicit authorization | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | IMPLEMENTED | nothing pushed, tagged or published (A9) |  |
| SAFE-16 | Container checks never equated with host SELinux enforcement | MDP p.5-7,18,22 | MIN | - | IMPL | D1 | Safety/negative tests + review | NOT_STARTED | applies from Day 4 (SELinux in the Rocky VM); doctor already reports SELinux support and enforcement separately (tests/regression/test_selinux_semantics.py) |  |

### Process

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| PROC-01 | Read both PDFs completely | MDP p.19,22-23 | MIN | - | PROC | D0 | Gate report review | DONE | docs/history/phase0/pdf_checksums.sha256; docs/history/development/PHASE_0_FINAL_REPORT.md |  |
| PROC-02 | Inventory environment without changing host configuration | MDP p.19,22-23 | MIN | - | PROC | D0 | Gate report review | DONE | docs/history/phase0/environment_probe_corrected.txt; readiness_probe.txt |  |
| PROC-03 | Identify conflicts and environment blockers | MDP p.19,22-23 | MIN | - | PROC | D0 | Gate report review | DONE | docs/history/development/PHASE_0_FINAL_REPORT.md; docs/history/development/RISK_REGISTER.md |  |
| PROC-04 | Minimum targets are release requirements; higher targets optional | MDP p.19,22-23 | MIN | - | PROC | D0 | Gate report review | DONE | docs/release/qualification/ACCEPTANCE_CRITERIA.md |  |
| PROC-05 | Never silently change the plan (change proposals PCR-nn need approval) | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-06 | Build minimal default path before expanding catalogue | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-07 | Daily gate status report | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-08 | Feature freeze after Day 5 | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-09 | Never invent benchmarks, screenshots, CI runs, coverage or test counts | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-10 | Guided demos and case studies never counted as verified experiments | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-11 | Record all failed trials | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-12 | Re-run clean installation and default workflow | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-13 | Evaluate A01-A20 independently of implementation claims | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-14 | If blocked, deliver a labeled safe partial snapshot | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |
| PROC-15 | Reduce optional scope before safety or verification | MDP p.19,22-23 | MIN | - | PROC | D1-D7 | Gate report review | NOT_STARTED |  |  |

### Daily gate

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| GATE-G1 | install, list, execute one real experiment and inspect evidence | MDP p.19 | MIN | - | PROC | D1 | docs/release/qualification/ACCEPTANCE_CRITERIA.md gate checks | DONE | G1 PASS after final qualification 2026-12-08 (internal self-review, not external): docs/history/day1/g1_verification_2026-12-08.txt; docs/history/development/DAY_01_FINAL_REPORT.md sections 11 and 14 |  |
| GATE-G2 | system and Bash tests pass; unsafe storage rejected | MDP p.19 | MIN | - | PROC | D2 | docs/release/qualification/ACCEPTANCE_CRITERIA.md gate checks | DONE | G2 PASS 2026-12-08 (internal self-review, not external): docs/history/development/DAY_02_FINAL_REPORT.md; docs/history/day2/g2_verification_2026-12-08.txt |  |
| GATE-G3 | default lab deploys; core services verified | MDP p.19 | MIN | - | PROC | D3 | docs/release/qualification/ACCEPTANCE_CRITERIA.md gate checks | DONE | G3 PASS 2026-12-08 (internal self-review, not external): docs/history/development/DAY_03_FINAL_REPORT.md; docs/history/day3/g3_verification_2026-12-08.txt |  |
| GATE-G4 | five verified fault/recovery scenarios | MDP p.19 | MIN | - | PROC | D4 | docs/release/qualification/ACCEPTANCE_CRITERIA.md gate checks | DONE | G4 PASS 2026-12-08 (internal self-review, not external): docs/history/development/DAY_04_FINAL_REPORT.md; docs/history/day4/g4_verification_2026-12-08.txt |  |
| GATE-G5 | feature freeze; scope and exclusions recorded | MDP p.19 | MIN | - | PROC | D5 | docs/release/qualification/ACCEPTANCE_CRITERIA.md gate checks | DONE | G5 PASS: checks PASS on 948811c pre-audit (docs/history/day5/g5_verification_2026-12-08.txt), Days 1-5 retrospective audit closed 28 defects, G1-G5 requalified PASS on db79a8d (docs/history/hardening/g5_requalification_2026-12-09.txt); internal self-review, not external; docs/history/development/POST_AUDIT_GATES.md |  |
| GATE-G6 | no known critical or high-severity safety defects | MDP p.19 | MIN | - | PROC | D6 | docs/release/qualification/ACCEPTANCE_CRITERIA.md gate checks | DONE | G6 PASS 2026-12-09 (internal self-review, not external): 0 open Critical/High defects, 1102 tests passed, clean install on 3.12-3.14, make ci PASS; docs/history/development/DAY_06_FINAL_REPORT.md; docs/history/day6/g6_verification_2026-12-09_r2.txt |  |
| GATE-G7 | GO only if mandatory acceptance gates satisfied | MDP p.19 | MIN | - | PROC | D7 | docs/release/qualification/ACCEPTANCE_CRITERIA.md gate checks | IN_PROGRESS | Day 7 2026-12-09: A01-A20 evaluated, none FAIL; recommendation CONDITIONAL GO; awaiting owner release decision and A11/A18/A19/A20 dispositions; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |

### Acceptance gate

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| ACC-A01 | Clean package installation | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: wheel + sdist built twice byte-identical; wheel installed with the lock on CPython 3.12.16 and 3.14.4, sdist installed; linuxforge --version 1.0.0rc1; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A02 | CLI functionality | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: cli-marked tests pass (CLI-01..18 forms of the 12 commands; exit codes); docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A03 | Schema enforcement | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: schema/allowlist negative tests pass; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A04 | Reproducible default Docker lab | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: lab down/up from clean twice: 5 containers, DB healthy, ports on 127.0.0.1; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A05 | At least 30 verified experiments and 15 scripts | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: full catalogue re-run on 1.0.0rc1: 36/36 PASS, coverage verified_here 36, 0 stale; 25 SCR scripts + 2 helpers, 139 script tests; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A06 | At least five verified fault/recovery scenarios | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: FLT-01/02/06/07/10 PASS on 1.0.0rc1 with detected/recovered/phase timings in recovery.json; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A07 | Safe command execution | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: executor, allowlist and hostile-parameter tests pass; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A08 | Resource limit enforcement | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: EXP-054 PASS 10/10 (pids.max fork refusal, OOM kill under memory.max); docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A09 | Cleanup verification | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: after the run: 0 labelled containers/networks/volumes, 0 workspace dirs; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A10 | No unresolved critical defects | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: docs/traceability/DEFECT_CLOSURE_MATRIX.csv: 0 Critical, every defect CLOSED; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A11 | No known high-severity safety defects | MDP p.20 | MIN | - | PROC | D7 | Release blocker | IN_PROGRESS | Day 7 2026-12-09: no known open High defect (4 High, all CLOSED), but the criterion's method is an independent security review and only internal self-review exists (A10): owner disposition; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A12 | Evidence integrity | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: release evidence and tracked campaigns verify; a tampered copy is rejected; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A13 | At least three real benchmark campaigns | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: 7 qualifying campaigns (3 warm-ups + 30 trials, environment, summary.csv); docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A14 | Complete syllabus mapping and honest coverage statuses | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: build_matrices.py --check; every row has a status; DEMO/CASE never VERIFIED; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A15 | CI results and limitations | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: alternative path of the criterion: hosted CI NOT RUN (push not approved, A9) is stated in README/LIMITATIONS/ci.yml; the same steps PASS locally (make ci); docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A16 | README quick-start verified | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: fresh clone, every README command exit 0, no residue (docs/history/day7/quickstart_rerun_2026-12-09.txt; README unchanged since); docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A17 | License and dependency compliance | MDP p.20 | MIN | - | PROC | D7 | Release blocker | VERIFIED | Day 7 2026-12-09: Apache-2.0 LICENSE; 15 runtime components MIT/BSD/ISC/PSF-2.0, none copyleft or unknown (docs/release/sbom.cdx.json); docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A18 | Separate review pass | MDP p.20 | MIN | - | PROC | D7 | Release blocker | IN_PROGRESS | Day 7 2026-12-09: separate internal review passes only (A10); no independent review: OUTSTANDING for owner disposition (docs/history/development/POST_AUDIT_GATES.md section 5); docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A19 | Academic report | MDP p.20 | MIN | - | PROC | D7 | Academic deliverable | IN_PROGRESS | Day 7 2026-12-09: private academic report, removed from the public software tree by owner decision; historical outputs; student details/certificate and rendering to ~25-30 pages remain; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| ACC-A20 | Live demo rehearsal | MDP p.20 | MIN | - | PROC | D7 | Academic deliverable | IN_PROGRESS | Day 7 2026-12-09: scripted rehearsal PASS (docs/history/day7/demo_rehearsal_2026-12-09.txt); the narrated 5-8 min presenter rehearsal is not yet done; docs/release/qualification/RELEASE_ACCEPTANCE.md; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |

### Release

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| REL-01 | README: quick start, real demo recording, architecture diagram, catalogue, verified benchmark chart, CI status, environments, limitations, academic context | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: README: quick start, architecture diagram, catalogue, benchmark chart from real data, CI status, demo transcript (scripted; no screen recording made) |  |
| REL-02 | License file | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | LICENSE |  |
| REL-03 | Dependency lock | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: requirements.lock (exact versions, no hashes: docs/limitations.md) |  |
| REL-04 | SBOM if feasible | MDP p.21 | STR | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: docs/release/sbom.cdx.json (CycloneDX 1.5, runtime components; scripts/sbom.py) |  |
| REL-05 | Security boundaries document | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: SECURITY.md and docs/safety-boundaries.md |  |
| REL-06 | Contribution information | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: CONTRIBUTING.md |  |
| REL-07 | Final changelog | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: CHANGELOG.md (Days 1-7) |  |
| REL-08 | Source distribution and wheel | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | VERIFIED | Day 7 2026-12-09: dist/ wheel + sdist built reproducibly and installed (A01); local only, not published; docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| REL-09 | Representative redacted evidence | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: docs/evidence/runs: 6 bundles scanned for user/host/home/host IP/MAC/keys (none) and verified |  |
| REL-10 | Release checksums | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: docs/release/SHA256SUMS (wheel, sdist, SBOM) written by scripts/g7_verify.sh |  |
| REL-11 | No future roadmap | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: no roadmap: README/RELEASE_NOTES maintenance statement |  |
| REL-12 | Academic report ~25-30 pages with prescribed sections, real outputs | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | IN_PROGRESS | Day 7 2026-12-09: report written; student completion and rendering remain (ACC-A19) |  |
| REL-13 | Presentation: 14 prescribed slides | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: private academic presentation (not distributed): the 14 prescribed slides, offline |  |
| REL-14 | Live demo 5-8 min: doctor, FS+Bash, HTTPS+DB, owned fault, restoration, HTML report, benchmark, coverage | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | IN_PROGRESS | Day 7 2026-12-09: scripts/demo.sh + docs/demo-runbook.md cover doctor, FS+Bash, HTTPS+DB, owned fault, restoration; live narrated demo not yet given |  |
| REL-15 | Maintenance statement: completed, time-bounded project | MDP p.21 | MIN | - | DOC | D7 | Release checklist review | DONE | Day 7 2026-12-09: maintenance statement in README, RELEASE_NOTES and the academic report |  |
| REL-16 | Offline demo rehearsal | MDP p.21 | TGT | - | DOC | D7 | Release checklist review | VERIFIED | Day 7 2026-12-09: offline scripted rehearsal: every step exit 0 (docs/history/day7/demo_rehearsal_2026-12-09.txt) |  |

### Release metric

| ID | Requirement | Source | Pri | Env | Cov | Day | Verification | Status | Evidence | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| MET-01 | Verified experiments: min 30 / target 45 / stretch 60 | MDP p.3 | MIN | - | PROC | D7 | Counted from evidence only | VERIFIED | Day 7 2026-12-09: 36 verified on 1.0.0rc1 (min 30 met; target 45 not met); docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| MET-02 | Bash scripts: min 15 / target 25 / stretch 25 | MDP p.3 | MIN | - | PROC | D7 | Counted from evidence only | VERIFIED | Day 7 2026-12-09: 25 SCR scripts (target 25 met); docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| MET-03 | Verified fault scenarios: min 5 / target 8 / stretch 10 | MDP p.3 | MIN | - | PROC | D7 | Counted from evidence only | VERIFIED | Day 7 2026-12-09: 5 verified fault scenarios (min 5 met; target 8 not met); docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| MET-04 | Meaningful automated tests: min 70 / target 120 / stretch 150+ | MDP p.3 | MIN | - | PROC | D7 | Counted from evidence only | VERIFIED | Day 7 2026-12-09: make check 1103 collected / 1103 passed (stretch 150+ met); docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| MET-05 | Benchmark campaigns: min 3 / target 5 / stretch 8 | MDP p.3 | MIN | - | PROC | D7 | Counted from evidence only | VERIFIED | Day 7 2026-12-09: 7 qualifying campaigns (target 5 met; stretch 8 not met); docs/history/day7/g7_verification_2026-12-09_r2.txt |  |
| MET-06 | Tested backends: min 2 / target 2 / stretch 3 | MDP p.3 | MIN | - | PROC | D7 | Counted from evidence only | VERIFIED | Day 7 2026-12-09: 2 tested backends: native and rootless Docker (target 2 met; VM guided only) |  |
| MET-07 | Syllabus units mapped: min 6 / target 6 / stretch 6 | MDP p.3 | MIN | - | PROC | D7 | Counted from evidence only | DONE | Day 7 2026-12-09: all 6 units mapped in SYLLABUS_TRACEABILITY_MATRIX (mapped is not verified) |  |
| MET-08 | Practical categories mapped: min 13 / target 13 / stretch 13 | MDP p.3 | MIN | - | PROC | D7 | Counted from evidence only | DONE | Day 7 2026-12-09: all 13 practical categories mapped (mapped is not verified; LAB04 storage blocked) |  |
<!-- END GENERATED:req-tables -->
