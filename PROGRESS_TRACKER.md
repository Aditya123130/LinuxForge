# LinuxForge 1.0 — Progress Tracker (gate ledger)

Read this first (both agents). Update at every gate and whenever ownership of work changes.

## Current state
| | |
|---|---|
| Last updated | 2026-12-08 |
| Phase | **0 CLOSED (owner accepted 2026-12-08); Day 1 COMPLETE - engineering G1 PASS, owner acceptance pending** |
| Decision | Phase 0 CONDITIONAL GO accepted (A1); Day 1 authorized (A7); push NOT approved (A9) |
| Production code | `src/linuxforge/` 1.0.0.dev1 (Day 1 core); EXP-001, EXP-002, EXP-009 |
| Git | `main` = baseline `6826351`; Day 1 on local branch `day1/core` (merge to `main` after G1 acceptance + review); origin set (private), **nothing pushed** |
| Work in progress | None. Waiting for owner G1 acceptance and Codex review of `day1/core`; Day 2 not started |

## Phase 0 deliverables
| # | Deliverable | Status |
|---|---|---|
| 1 | CLAUDE.md | DONE |
| 2 | README.md | DONE |
| 3 | PROJECT_CHARTER.md | DONE |
| 4 | MASTER_EXECUTION_PLAN.md | DONE |
| 5 | REQUIREMENTS_MATRIX.md + .csv | DONE (409 requirements, generated) |
| 6 | SYLLABUS_TRACEABILITY_MATRIX.md + .csv | DONE (190 rows, generated) |
| 7 | ARCHITECTURE.md | DONE |
| 8 | ENVIRONMENT_READINESS.md | DONE (re-probed 2026-12-08) |
| 9 | RISK_REGISTER.md | DONE |
| 10 | ACCEPTANCE_CRITERIA.md | DONE |
| 11 | SAFETY_BOUNDARIES.md | DONE |
| 12 | TEST_STRATEGY.md | DONE |
| 13 | DAY_01_EXECUTION_PLAN.md | DONE |
| 14 | PROGRESS_TRACKER.md | DONE |
| 15 | PHASE_0_FINAL_REPORT.md | DONE |
| + | CONTRIBUTING.md, .gitignore, LICENSE, docs/phase0/ | DONE |

## Verified in Phase 0 (with evidence)
- PDFs read completely; checksums OK (`docs/phase0/pdf_checksums.sha256`).
- PH0-DEF-001 SELinux false positive fixed; `docs/phase0/test_env_probe.sh` 24/24 PASS; ShellCheck clean.
- Dependencies validated on CPython 3.12.16, 3.13.18, 3.14.4 (`docs/phase0/python_dependency_validation.txt`).
- Matrix counts enforced: `python3 docs/phase0/build_matrices.py --check` → OK.
- Environment re-probed 2026-12-08 (`docs/phase0/*_2026-12-08.txt`).

## Metrics (verified only)
| Metric | Minimum | Current |
|---|---|---|
| Verified experiments | 30 | 3 (EXP-001, EXP-002, EXP-009: executed PASS + verified evidence, native, 2026-12-08) |
| Bash scripts | 15 | 0 |
| Verified fault scenarios | 5 | 0 |
| Meaningful automated tests | 70 | 299 pytest cases from 149 test functions, all passing locally 2026-12-08; coverage 87% (statements+branches) (shell regression script not counted) |
| Benchmark campaigns | 3 | 0 |
| Tested backends | 2 | 1 (native via experiments); rootless Docker backend foundation exercised by 8 tests, no Docker experiment yet |

## Owner decisions (2026-12-08)
A1 Phase 0 accepted · A2 baseline commit approved · A3 rootless Docker approved (no `docker` group) · A4 KVM corrected by owner (persistent udev change needs approval) · A5 Rocky Linux 9 VM approved · A6 PCR-04 approved; PCR-01/02/03 pending · A7 Day 1 approved · A8 local commits approved · **A9 push/publication NOT approved**.

## Open blockers / obligations
- Hosted CI (A15) cannot run: push not approved (A9). Workflow `.github/workflows/ci.yml` written, NOT RUN.
- `requirements.lock` validated on CPython 3.14.4 only (R-28).
- G1 owner acceptance and Codex review of `day1/core` pending; merge to `main` waits for both.
- `/dev/kvm` group and rootless Docker persistence across WSL restart unverified (R-03, R-25).
- Container enforcement now exercised for memory (OOM kill), pids (fork refused), CPU quota (throttled), network none and read-only rootfs by `tests/docker/test_docker_enforcement.py`; block-I/O limits unsupported (R-24).

## Defects
| ID | Severity | Description | Status | Regression test |
|---|---|---|---|---|
| PH0-DEF-001 | medium | Probe reported SELinux mounted when only the empty mount-point directory existed | FIXED 2026-12-06 | `docs/phase0/test_env_probe.sh`; Python port `tests/regression/test_selinux_semantics.py` (differential vs shell) |
| D1-DEF-001 | medium | Executor waited for the full timeout (and reported TIMEOUT) when a command exited but a background child kept its output pipe open | FIXED 2026-12-08 before first commit | `tests/unit/test_executor.py::test_background_descendant_is_killed_without_waiting_for_timeout` |
| D1-DEF-002 | medium | SeaBIOS skipped the virtio root disk of the Rocky GenericCloud image ("No bootable device") | FIXED 2026-12-08 (`bootindex=0`, `-boot strict=on`) | VM boot record `docs/day1/rocky_vm_qualification_2026-12-08.txt` |
| D1-DEF-003 | medium | `Workspace.chmod` opened files `O_RDONLY`, so a mode-0000 file could not be restored (EXP-009 ERROR) | FIXED 2026-12-08 (`O_PATH`+`O_NOFOLLOW`) | `tests/unit/test_workspace_guards.py::test_chmod_can_restore_a_mode_0000_file` |
| D1-DEF-004 | low | VM data-disk check ran `blkid -p` without guest sudo, so "blank" was not evidence | FIXED 2026-12-08 (guest `sudo -n blkid -p`, rc 0/2/other) | corrected re-run in the VM record |

## Daily gates
| Gate | Date | Result | Report |
|---|---|---|---|
| G1 | 2026-12-08 | **PASS (engineering)**; owner acceptance + Codex review pending | `DAY_01_FINAL_REPORT.md` §11, `docs/day1/g1_verification_2026-12-08.txt` |
| G2 | — | NOT STARTED | — |
| G3 | — | NOT STARTED | — |
| G4 | — | NOT STARTED | — |
| G5 | — | NOT STARTED | — |
| G6 | — | NOT STARTED | — |
| G7 | — | NOT STARTED | — |

## Gate reports
(Appended here from Day 1 using the template in `MASTER_EXECUTION_PLAN.md` §5.)

### Day 1 checkpoint 2026-12-08 (recovery point)
- Done: package, strict YAML/schema, operation + experiment registries, capabilities/doctor, executor, workspace, lifecycle, assertions, evidence writer/verifier, native + rootless Docker backends, CLI, EXP-001/002, 277 tests, Makefile, requirements.lock, CI workflow (NOT RUN), clean-venv demo (`docs/day1/clean_install_demo_2026-12-08.txt`).
- Next: Rocky VM boot qualification; matrix status update via generator; Day 1 docs; G1.

### G1 gate report - 2026-12-08
- Result: **engineering PASS**, all 8 checks (report.html deferred to Day 5, recorded in manifests). Details: `DAY_01_FINAL_REPORT.md`.
- Verified: EXP-001, EXP-002, EXP-009 (native) with verified evidence from a clean wheel install; rootless Docker enforcement (memory, pids, CPU, network none, read-only rootfs); Rocky 9.9 VM boot, SELinux enforcing, firewalld, blank data disks, storage tooling, clean shutdown.
- Requirements: 64 VERIFIED, 9 IMPLEMENTED, 6 IN_PROGRESS, 8 DONE, 322 NOT_STARTED (409). Day-1-planned: 51 VERIFIED / 67.
- Not verified: hosted CI (not run), lock on 3.12/3.13, WSL-restart persistence of rootless Docker and `/dev/kvm`.
- Next: owner G1 decision; Codex review; then `DAY_02_EXECUTION_PLAN.md`. Day 2 NOT started.
