# LinuxForge 1.0 — Progress Tracker (gate ledger)

Read this first. Claude Code is the sole engineering agent (owner decision A10, 2026-12-08). Update at every gate and checkpoint.

## Current state
| | |
|---|---|
| Last updated | 2026-12-09 |
| Phase | **AI-assisted review remediation COMPLETE (2026-12-09). LF-REV-001..004 reproduced, corrected and regression-tested (`FINAL_REVIEW_FINDINGS_CLOSURE.md`). G7 r3 on the clean corrected source `a4366b7` (version 1.0.0): 16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL; `make check` 1196/1196; CONDITIONAL GO (`RELEASE_ACCEPTANCE.md` §8). A11/A18 still need an independent HUMAN review of the new archive. STOPPED at the owner release boundary** |
| Decision | Continuous execution through Days 2-7 authorized (A10); push/publication NOT approved (A9) |
| Production code | `src/linuxforge/` **1.0.0** (local, untagged); 36 experiments verified (EXP-001...020, 028, 029, 033, 034, 035, 043-048, 053, 054, 058-060); 25 SCR Bash lab scripts (+2 helpers); 100 registered operations; default Compose lab; 5 fault scenarios (FLT-01, 02, 06, 07, 10); 7 qualifying benchmark campaigns; HTML reports and `coverage --html` overview; 56 defects, all CLOSED |
| Git | see the latest gate report below for `main`; original Day 1 candidate kept as `day1/candidate-g1`; origin set (private), **nothing pushed** |
| Work in progress | None. Awaiting: independent human reviews A11/A18 of the NEW archive (handover kit in `dist/review/`; exact source in `FINAL_RELEASE_ARTIFACTS.md`); A19/A20 (student); owner decisions on release |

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
| 13 | docs/history/development/DAY_01_EXECUTION_PLAN.md | DONE |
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
| Metric | Minimum | Current (after the hardening requalification, 2026-12-09) |
|---|---|---|
| Verified experiments | 30 | 36 (executed PASS + verified evidence; 21 native class A, 7 rootless lab container incl. EXP-053/054, 5 default Compose lab, 3 Day 1) |
| Bash scripts | 15 | 25 SCR scripts (+2 helpers), ShellCheck/bash -n clean, tested |
| Verified fault scenarios | 5 | 5 (FLT-01, 02, 06, 07, 10; separated confirmation/detection/restoration/cleanup timings) |
| Meaningful automated tests | 70 | 1103 collected / 1103 passed / 0 failed / 0 skipped (`make check` on `97f8e59`, G7); line 95.90%, branch 90.07% measured after the audit (`COVERAGE_IMPROVEMENT_REPORT.md`) |
| Benchmark campaigns | 3 | 7 qualifying (BENCH-01...06, 08; 3 warm-ups + 30 trials, raw CSV in `docs/day5/benchmarks/`); BENCH-07 not implemented |
| Tested backends | 2 | 2 (native; rootless Docker: run containers + Compose lab); Rocky VM boot-qualified only |

## Owner decisions (2026-12-08)
A1 Phase 0 accepted · A2 baseline commit approved · A3 rootless Docker approved (no `docker` group) · A4 KVM corrected by owner (persistent udev change needs approval) · A5 Rocky Linux 9 VM approved · A6 PCR-04 approved; PCR-01/02/03 pending · A7 Day 1 approved · A8 local commits approved · **A9 push/publication NOT approved** · A10 Codex review withdrawn; Claude Code is the sole agent, performs separate internal review passes (never described as independent), advances automatically through qualified gates and integrates locally (fast-forward preferred); hard boundaries in the 2026-12-08 mandate §23 still need explicit approval.

## Open blockers / obligations
- Hosted CI (A15) cannot run: push not approved (A9). Workflow `.github/workflows/ci.yml` written, NOT RUN.
- A18 (separate review) will be met by an internal self-review pass per A10, disclosed as not independent.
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
| D1-DEF-005 | medium | `doctor` showed PASS bundles as previously verified even after the definition or tool version changed | FIXED 2026-12-08 (staleness check) | `tests/cli/test_cli.py::test_doctor_marks_evidence_stale_when_definition_changes` |
| D2-DEF-001..004 | high..low | See `docs/history/development/DAY_02_FINAL_REPORT.md` §6 | FIXED 2026-12-08 | listed there |
| D3-DEF-001 | high | Generic `cleanup` would force-remove the Compose lab's containers (selected by the ownership label alone), orphaning its networks/state | FIXED 2026-12-08 (per-run label required) | `tests/docker/test_default_lab.py::test_generic_cleanup_never_touches_the_compose_lab` |
| D3-DEF-002..004 | low | ssh timeout ignored the step deadline; docs said `docker compose cp`; sqlite connections leaked in two tests | FIXED 2026-12-08 | see `docs/history/development/DAY_03_FINAL_REPORT.md` §6 |
| D4-DEF-001 | high | `lab_service_start` reported ok for a crash-looping service, so FLT-01 cleanup could claim a broken lab was restored | FIXED 2026-12-08 (settle + re-check + raise) | `tests/unit/test_fault_operations.py::test_d4_def_001_crash_looping_service_is_not_reported_started` |
| D4-DEF-002..004 | high..low | Lab services not restartable (entrypoints, CAP_KILL); probe accepted as recovery action; FIFO could block `replace_content` | FIXED 2026-12-08 | see `docs/history/development/DAY_04_FINAL_REPORT.md` §6 |
| D5-DEF-001..003 | medium..low | Campaign interrupt outside a run left no record; `report -o` traceback; EXP-054 pids probe aborted (busybox) and blocked cleanup | FIXED 2026-12-08 | see `docs/history/development/DAY_05_FINAL_REPORT.md` §7 |
| D1-DEF-006 | medium | Deeply nested YAML within the size limit crashed the loader with RecursionError | FIXED 2026-12-08 (event-stream depth bound) | `tests/unit/test_yaml_and_schema.py::test_deep_nesting_within_size_limit_is_rejected_not_crashed` |

## Daily gates
| Gate | Date | Result | Report |
|---|---|---|---|
| G1 | 2026-12-08 | **PASS** (final qualification, internal self-review) | `docs/history/development/DAY_01_FINAL_REPORT.md` §11, §14 |
| G2 | 2026-12-08 | **PASS** (internal self-review) | `docs/history/development/DAY_02_FINAL_REPORT.md`; `docs/day2/g2_verification_2026-12-08.txt` |
| G3 | 2026-12-08 | **PASS** (internal self-review) | `docs/history/development/DAY_03_FINAL_REPORT.md`; `docs/day3/g3_verification_2026-12-08.txt` |
| G4 | 2026-12-08 | **PASS** (internal self-review) | `docs/history/development/DAY_04_FINAL_REPORT.md`; `docs/day4/g4_verification_2026-12-08.txt` |
| G5 | 2026-12-08 / 2026-12-09 | gate checks **PASS** on `948811c`; after the Days 1-5 audit, G1-G5 requalified **PASS** on `db79a8d` and G5 final **PASS** (internal self-review) | `docs/history/development/DAY_05_FINAL_REPORT.md`; `POST_AUDIT_GATES.md`; `docs/hardening/g{1..5}_requalification_2026-12-09.txt` |
| G6 | 2026-12-09 | **PASS** on `6fcbc94` (internal self-review; run 1 FAIL kept) | `docs/history/development/DAY_06_FINAL_REPORT.md`; `docs/day6/g6_verification_2026-12-09_r2.txt` |
| G7 | 2026-12-09 | **CONDITIONAL GO** recommended on `97f8e59`: 16 PASS, 4 CONDITION, 0 FAIL (internal self-review); owner decision pending | `docs/history/development/DAY_07_FINAL_REPORT.md`; `RELEASE_ACCEPTANCE.md`; `docs/day7/g7_verification_2026-12-09_r2.txt` |

## Gate reports
(Appended here from Day 1 using the template in `MASTER_EXECUTION_PLAN.md` §5.)

### Day 1 checkpoint 2026-12-08 (recovery point)
- Done: package, strict YAML/schema, operation + experiment registries, capabilities/doctor, executor, workspace, lifecycle, assertions, evidence writer/verifier, native + rootless Docker backends, CLI, EXP-001/002, 277 tests, Makefile, requirements.lock, CI workflow (NOT RUN), clean-venv demo (`docs/day1/clean_install_demo_2026-12-08.txt`).
- Next: Rocky VM boot qualification; matrix status update via generator; Day 1 docs; G1.

### G1 gate report - 2026-12-08
- Result: **engineering PASS**, all 8 checks (report.html deferred to Day 5, recorded in manifests). Details: `docs/history/development/DAY_01_FINAL_REPORT.md`.
- Verified: EXP-001, EXP-002, EXP-009 (native) with verified evidence from a clean wheel install; rootless Docker enforcement (memory, pids, CPU, network none, read-only rootfs); Rocky 9.9 VM boot, SELinux enforcing, firewalld, blank data disks, storage tooling, clean shutdown.
- Requirements: 64 VERIFIED, 9 IMPLEMENTED, 6 IN_PROGRESS, 8 DONE, 322 NOT_STARTED (409). Day-1-planned: 51 VERIFIED / 67.
- Not verified: hosted CI (not run), lock on 3.12/3.13, WSL-restart persistence of rootless Docker and `/dev/kvm`.
- Next: owner G1 decision; Codex review; then `docs/history/development/DAY_02_EXECUTION_PLAN.md`. Day 2 NOT started.

### G1 final qualification - 2026-12-08 - PASS
- Separate internal review pass (not external): `docs/history/development/DAY_01_FINAL_REPORT.md` §14. 16 outstanding Day-1 rows classified; none blocks G1.
- Defects fixed: D1-DEF-005 (stale evidence), D1-DEF-006 (YAML nesting crash). Python 3.12.16/3.13.18/3.14.4 qualified (R-28 closed).
- `make check` exit 0; pytest 303 collected / 303 passed / 0 failed / 0 skipped; coverage 87%.
- Requirements: 65 VERIFIED, 7 IMPLEMENTED, 7 IN_PROGRESS, 8 DONE, 322 NOT_STARTED. Traceability regenerated (`--check` OK).
- Integration: fast-forward of `main` to the qualified `day1/core` head (hash recorded in the Day 2 checkpoint).
- Next: Day 2 (`docs/history/development/DAY_02_EXECUTION_PLAN.md`) on `day2/system`.

### Day 2 checkpoint 2026-12-08 (recovery point)
- Branch `day2/system`. Commits: `d3ebcef` (history, suites, nested workspace), `32ff327` (operations: inspect, files, process, bash_lab, container; 27 Bash lab scripts; LabSession with `--init`; storage guard).
- `make check` exit 0: 561 passed / 0 failed (including 19 rootless-Docker lab tests); coverage 82%. No owned containers left behind.
- Lab image `linuxforge/lab-base:1.0` built locally (`make lab-image`; pinned Alpine digest). Nothing pushed.
- Next exact task: write the Day 2 experiment YAMLs (EXP-003...020, 043...048, 058...060) and Day 2 suites, run them and verify their evidence; EXP-021...026 stay BLOCKED (destructive storage needs owner authorization); then the review pass, G2 evaluation, `docs/history/development/DAY_02_FINAL_REPORT.md` and integration.

### G2 gate report - 2026-12-08 - PASS
- `scripts/g2_verify.sh` on clean commit `2a6526d` (exit 0): make check 593/593 passed, coverage 88%; 27 Bash lab scripts clean (25 SCR); storage guard 51 tests; `run --suite day2` PASS=26 (suite run `20261208T093951Z-d62a1240`), 26/26 bundles verified; no container residue; wheel runs a packaged script experiment.
- Internal review pass (self-review, not external) found and fixed D2-DEF-001 (scripts could run in the caller's cwd), D2-DEF-002 (SCR-16 LAN probing from the host), D2-DEF-003 (zombie crond; `--init`), D2-DEF-004 (gate script history limit).
- BLOCKED: EXP-021...026 (destructive storage in the VM; owner authorization required). Carried: SEC-004 su-to-root (guided), CORE-004 re-evaluation, package install/remove in a networked disposable container (Day 3).
- Requirements: 157 VERIFIED, 11 IN_PROGRESS, 7 IMPLEMENTED, 9 DONE, 6 BLOCKED, 219 NOT_STARTED. Syllabus trace: 44 VERIFIED, 7 IN_PROGRESS.
- Integration: `main` fast-forwarded to the `day2/system` head (hash in the Day 3 checkpoint). Nothing pushed.

### Day 3 checkpoint 2026-12-08 (recovery point)
- `main` fast-forwarded to `a99762b` (G2 PASS integrated). Day 3 branch `day3/lab` created from it. Nothing pushed.
- Next exact task: write `docs/history/development/DAY_03_EXECUTION_PLAN.md` from `MASTER_EXECUTION_PLAN.md` (Day 3 row, G3), then implement `lab up/down` (labelled rootless-Docker network and services built from the pinned Alpine base, ports bound to 127.0.0.1 only), DNS, SSH, Apache, LAMP + HTTPS with a local CA, and EXP-033/034/035.
- Done since: Day 3 plan; five lab images (`make lab-images`); `laboratories/compose.yaml`; `src/linuxforge/lab/`; CLI `lab up/down/status`; `lab_running`; `operations/lab_services.py`; EXP-028/029/033/034/035; tests; `scripts/g3_verify.sh` (commits `a8ad74e`, `1315544`).

### G3 gate report - 2026-12-08 - PASS
- `scripts/g3_verify.sh` on clean commit `1315544` (exit 0, 17 checks): make check 655/655 passed, coverage 88%; compose safety + lab unit tests 60 passed; `lab up` twice from a clean state with every published port on 127.0.0.1 and the backend network internal; `run --suite day3` PASS=5 (suite run `20261208T114013Z-24a8159a`), 5/5 bundles verified, no key/cert/password/host/user leak; `lab down` verified with 0 labelled containers/networks and no state dir after each cycle; the wheel brings the lab up, runs EXP-034 and takes it down from outside the repo.
- Internal review pass (self-review, not external): D3-DEF-001 (generic cleanup could remove the Compose lab) fixed with a regression test; D3-DEF-002..004 low.
- Not done: EXP-037...042 target services (descope ladder); class C networking stays VM/guided; package install/remove (U4-15) carried; NET-016..018 not started.
- Requirements: 178 VERIFIED, 19 IN_PROGRESS, 6 IMPLEMENTED, 10 DONE, 6 BLOCKED, 190 NOT_STARTED. Syllabus trace: 59 VERIFIED, 9 IN_PROGRESS.
- Integration: `main` fast-forwarded to the `day3/lab` head (hash in the Day 4 checkpoint). Nothing pushed.

### Day 4 checkpoint 2026-12-08 (recovery point)
- `main` fast-forwarded to `b5be69b` (G3 PASS integrated). Day 4 branch `day4/faults` created from it. Nothing pushed. No owned container left in the rootless daemon.
- Next exact task: write `docs/history/development/DAY_04_EXECUTION_PLAN.md` from `MASTER_EXECUTION_PLAN.md` (Day 4 row) and `ACCEPTANCE_CRITERIA.md` G4; design the fault + recovery engine (REC-001...012 phases with separated confirmation/detection/restoration/cleanup timings, bounded retries, a recovery failure forcing FAIL); implement the mandatory faults FLT-01 (stop lab web -> HTTPS health restored), FLT-02 (terminate owned process -> replacement responds), FLT-06 (permissions), FLT-07 (file checksum), FLT-10 (stop owned container -> service functional), then FLT-03...05 if time allows; tests for forced recovery failure -> FAIL and interrupted-run cleanup.
- Done since: Day 4 plan; recovery engine, FLT schema and catalogue, probe-flagged operations (`62a3e89`); fault operations, FLT-01/02/06/07/10, `linuxforge fault`, restart-safe lab images, tests (`6ae8f15`); `scripts/g4_verify.sh` (`458f312`).

### G4 gate report - 2026-12-08 - PASS
- `scripts/g4_verify.sh` on clean commit `458f312` (exit 0, 12 checks): make check 705/705 passed, coverage 88%; 39 recovery-engine and fault-operation tests (failed recovery -> FAIL, failed cleanup -> FAIL, interrupt -> cleaned up, D4-DEF-001 regression); `fault --list` 5 implemented / 10 planned; `run --suite day4` with the lab up PASS=5 (suite run `20261208T121527Z-76e43568`), 5/5 bundles verified with all four timings, no leak; lab up and EXP-034 PASS after FLT-01; `lab down` verified; class A suite repeated twice (PASS, timings stable); no lab/run container, network or responder left.
- Internal review pass (self-review, not external): D4-DEF-001 (crash-looping service reported started) high, D4-DEF-002 (lab services not restartable) high, D4-DEF-003 (probe as recovery) medium, D4-DEF-004 (FIFO) low; all fixed.
- Not done: FLT-03/04/05/08/09 (optional); U4-15 carried; no benchmark campaign yet (Day 5).
- Requirements: 201 VERIFIED, 20 IN_PROGRESS, 6 IMPLEMENTED, 11 DONE, 6 BLOCKED, 165 NOT_STARTED. Syllabus trace: 59 VERIFIED, 9 IN_PROGRESS (unchanged).
- Integration: `main` fast-forwarded to the `day4/faults` head (hash in the Day 5 checkpoint). Nothing pushed.

### Day 5 checkpoint 2026-12-08 (recovery point)
- `main` fast-forwarded to `7f59d2f` (G4 PASS integrated). Day 5 branch `day5/bench` created from it. Nothing pushed. No LinuxForge container, network or responder left.
- Next exact task: `docs/history/development/DAY_05_EXECUTION_PLAN.md` work package 1 (HTML report with Jinja2 autoescape, included in new bundles, `linuxforge report`), then the benchmark engine and the BENCH-01/03/06 campaigns (3 warm-ups + 30 trials, raw CSV), `linuxforge coverage`, case studies, feature freeze and G5.
- Done since: Day 5 plan; HTML report and benchmark engine (`63e2a1c`); case studies and campaign raw data (`78e31a5`); `linuxforge coverage`, EXP-053/054 (`f289258`); `scripts/g5_verify.sh` (`759b683`); review fixes D5-DEF-001/002 (`948811c`).

### Feature freeze (G5) - 2026-12-08 - PROVISIONAL (finalized after the Days 1-5 retrospective audit)
- **In scope (frozen, 1.0 feature set):** CLI `list, validate, run (--suite/--all/--dry-run), fault, lab up/down/status, doctor, verify-evidence, report, benchmark, coverage, cleanup`; 36 experiments, 5 fault scenarios, 7 benchmark campaigns (BENCH-01...06, 08), 25 SCR scripts; backends native + rootless Docker (run containers, Compose lab); evidence bundles with `report.html` and campaign directories; case studies and guides in `docs/case_studies/`.
- **Out of scope for 1.0 (recorded, not claimed):** BENCH-07 (needs FLT-08/09); FLT-03/04/05/08/09; EXP-037...042; EXP-055/056/057 (class C VM/cluster) and any local Kubernetes run; EXP-021...026 destructive storage (needs owner authorization); hosted CI (push not authorized, A9).
- **After the freeze (Days 6-7):** fixes, tests, hardening and documents only. A new feature needs an owner decision recorded here.

### G5 gate report - 2026-12-08 - gate checks PASS (pre-audit; final decision after the retrospective)
- `scripts/g5_verify.sh` on clean commit `948811c` (exit 0, 16 checks): make check 733/733 passed, coverage 88%; 24 report-escaping and benchmark tests; 7 tracked campaigns intact and qualifying; BENCH-01/03/06 re-run qualifying (`20261208T125625Z-d46ccb0d`, `...125628Z-4dee6613`, `...125635Z-b71a57d9`); suite virtualization PASS (`20261208T125641Z-a88e9953`: EXP-053 16/16, EXP-054 10/10, bundles verified); report.html 0 script tags, CSP present; coverage 36/36 experiments and 5/5 faults verified here; wheel run/report/benchmark from a clean venv; no residue. An earlier full PASS on `759b683` (before the review fixes) is kept as `docs/day5/g5_verification_2026-12-08_pre_review_759b683.txt`.
- Internal review pass (self-review, not external): D5-DEF-001 (interrupt outside a run left no campaign record) low, D5-DEF-002 (`report -o` traceback) low, both fixed with regression tests; D5-DEF-003 (EXP-054 pids probe, found by an honest ERROR before commit) medium, fixed.
- Not done: BENCH-07, EXP-055/056/057, Kubernetes local run (guide only), FLT-03/04/05/08/09, EXP-037...042, U4-15, destructive storage; hosted CI not run.
- Requirements: 230 VERIFIED, 20 IN_PROGRESS, 6 IMPLEMENTED, 11 DONE, 9 DOCUMENTED, 1 DEMONSTRATED, 6 BLOCKED, 126 NOT_STARTED. Syllabus trace: 62 VERIFIED, 10 IN_PROGRESS, 33 DOCUMENTED, 2 DEMONSTRATED, 83 NOT_STARTED.
- Integration: deferred. The owner's hardening instruction (2026-12-08) requires the Days 1-5 retrospective audit and G1-G5 requalification before the freeze is finalized and `main` is fast-forwarded. Nothing pushed.

### Days 1-5 retrospective hardening audit - 2026-12-08/09 - COMPLETE
- Branch `hardening/days1-5` from `a864e59`. Internal self-review only: no independent review.
- **Documents:**
  - `docs/history/development/DAYS_01_TO_05_COMPREHENSIVE_AUDIT.md`;
  - `SECURITY_ADVERSARIAL_TEST_REPORT.md` (campaigns A-H);
  - `COVERAGE_IMPROVEMENT_REPORT.md`;
  - `DEFECT_CLOSURE_MATRIX.csv` (49 defects, all CLOSED);
  - `REQUIREMENTS_GAP_CLOSURE.md`;
  - `POST_AUDIT_GATES.md`.
- **Defects:** HRD-001..028. None Critical or High; 8 Medium, 2 Low-Medium, 18 Low. All closed with regression tests, except HRD-027, closed by document review.
- **Gap closures:** CORE-004, SEC-017, NET-001/002/007, SAFE-09, SAFE-12, TST-05.
- **Supply chain:** H-05 closed (`lab-base` packages pinned). Open for owner disposition: H-01 (CI actions pinned by tag), H-02 (lock without hashes), H-03 (no vulnerability scan).
- **Coverage:** line 89.54% → 95.90% and branch 77.83% → 90.07% (clean worktree baseline: 90.58% / 79.55%). The 11 critical modules are all at 95.9% line or above.
- **Requalification:** G1-G5 PASS on `db79a8d` (70 checks; records in `docs/hardening/g{1..5}_requalification_2026-12-09.txt`). Original gate records unchanged.
- **Requirements:** 239 VERIFIED, 13 IN_PROGRESS, 5 IMPLEMENTED, 12 DONE, 9 DOCUMENTED, 1 DEMONSTRATED, 6 BLOCKED, 124 NOT_STARTED.
- **A18:** independent review is OUTSTANDING for owner disposition at G7 (`POST_AUDIT_GATES.md` §5).
- **Incident:** a WSL restart (2026-12-09 00:18) wiped the session scratchpad. The hardening re-run bundles were lost; they are listed in `docs/hardening/reruns_2026-12-08.txt` and are not gate evidence. Nothing on the host was changed to recover.

### G5 final decision - 2026-12-09 - PASS
- G5 gate checks PASS on `948811c` (pre-audit) and again on `db79a8d` after the audit (`docs/hardening/g5_requalification_2026-12-09.txt`). Internal self-review.

### Feature freeze (G5) - 2026-12-09 - FINAL
- The scope recorded in the provisional freeze above stands.
- Gap closures added during the audit, under the owner's hardening instruction and before the freeze was finalized (no new experiment, fault, benchmark or command):
  - CORE-004 package discovery in `doctor`;
  - the SEC-017 negative control in EXP-033;
  - host interface, address and host-name inspection in EXP-019 (operations `inspect_network_interfaces`, `inspect_hostname`; 100 registered operations).
- Days 6-7: fixes, tests, hardening and documents only.

### Day 6 checkpoint 2026-12-09 (recovery point)
- `main` fast-forwarded from `7f59d2f` to the `hardening/days1-5` head; the hash is in the Day 6 gate report. Day 6 branch `day6/qualification` created from it. Nothing pushed. No LinuxForge container left.
- Next exact task: Day 6 (MASTER_EXECUTION_PLAN §2 and ACCEPTANCE_CRITERIA G6):
  1. `make ci` target mirroring `.github/workflows/ci.yml`;
  2. `SECURITY.md`, `LIMITATIONS.md`, `CHANGELOG.md`;
  3. test totals as collected/passed/failed/skipped;
  4. clean-install re-run (wheel and sdist, Python 3.12/3.13/3.14);
  5. a G6 script and record;
  6. internal review pass; G6 report.

### G6 gate report - 2026-12-09 - PASS
- `scripts/g6_verify.sh` on clean commit `6fcbc94` (9/9 checks; `docs/day6/g6_verification_2026-12-09_r2.txt`):
  - 0 open Critical/High defects (51 defects, all CLOSED);
  - `make check`: 1102 collected / 1102 passed / 0 failed / 0 errors / 0 skipped (JUnit);
  - `make ci`: PASS, 1065 passed, 37 Docker tests deselected (not counted as passed);
  - wheel and sdist contents complete;
  - wheel on CPython 3.12.16 / 3.13.18 / 3.14.4: 1065 passed each, EXP-001/002/009 verified;
  - sdist: install, run and verify;
  - documents present; no residue.
- Run 1 FAILED one check: D6-DEF-002, in the qualification script. It was fixed, and the failed record is kept as `docs/day6/g6_verification_2026-12-09.txt`.
- Internal review: D6-DEF-001 (README was still Phase 0) and D6-DEF-002, both Low, both fixed.
- Requirements: 244 VERIFIED, 16 DONE, 14 IN_PROGRESS, 9 DOCUMENTED, 1 DEMONSTRATED, 4 IMPLEMENTED, 6 BLOCKED, 115 NOT_STARTED.
- Report: `docs/history/development/DAY_06_FINAL_REPORT.md`. Hosted CI not run (A9). A18 outstanding for owner disposition.
- Integration: `main` fast-forwarded to the Day 6 head. Nothing pushed.

### Day 7 checkpoint 2026-12-09 (recovery point)
- Branch `day7/release` from `main` (the Day 6 head). Nothing pushed, tagged or published.
- Next exact task:
  1. README completion for REL-01: architecture diagram, experiment catalogue, a benchmark chart from the real campaign data, CI status, and a demo transcript;
  2. `scripts/demo.sh` rehearsal (REL-14/16, A20) with a recorded transcript;
  3. A01-A20 evaluation with evidence;
  4. academic report and 14-slide presentation (MDP p.21 sections);
  5. RELEASE_NOTES, SBOM, release checksums and representative redacted evidence;
  6. G7 record and release recommendation;
  7. stop at owner release approval.

### G7 gate report - 2026-12-09 - CONDITIONAL GO recommended (owner decision pending)
- `scripts/g7_verify.sh` on clean commit `97f8e59` (`docs/day7/g7_verification_2026-12-09_r2.txt`):
  - A01-A10, A12-A17 PASS;
  - A11, A18 CONDITION (no independent review, A10);
  - A19 CONDITION (student completes and renders the report);
  - A20 CONDITION (presenter rehearsal);
  - 0 FAIL.
- The same run: `make check` 1103/1103; two byte-identical builds; installs on 3.12.16 and 3.14.4 plus the sdist; the whole catalogue re-run on 1.0.0rc1 (36/36 experiments, 5/5 faults, 0 stale); no residue.
- Run 1 (dirty tree) found D7-DEF-002 (Low, misleading `lab up` message and G7 script line). Fixed in `413d222`; run 1 kept.
- Defects: 53, all CLOSED. Requirements: 269 VERIFIED, 30 DONE, 19 IN_PROGRESS, 9 DOCUMENTED, 4 IMPLEMENTED, 6 BLOCKED, 1 DEMONSTRATED, 71 NOT_STARTED.
- After G7 only documents changed. The artifacts and the README quick start were redone on the final commit (`docs/history/development/DAY_07_FINAL_REPORT.md` §4).
- Final artifacts: on `421e6b7`, wheel and sdist were built twice byte-identical, checked against `docs/release/SHA256SUMS`, installed and run (`docs/release/artifacts_check_2026-12-09.txt`). The README quick start was re-run from a fresh clone: 12/12 exit 0 (`docs/day7/quickstart_rerun_2026-12-09_r2.txt`). A rebuild at `0c88327` matches the checksums.
- Integration: `main` fast-forwarded locally to the `day7/release` head, the commit that adds this line (`git rev-parse main`). No LinuxForge container left.
- **STOP: owner release-approval boundary.** Nothing pushed, tagged or published.
- Next exact task, only on owner instruction:
  1. record the release decision and the A18/A11 disposition;
  2. if approved: version 1.0.0, rebuild and re-run G7;
  3. tag, push or publish only with separate approval.

### Frontend redesign and requalification - 2026-12-09 - CONDITIONAL GO stands (owner decision pending)
- **Skill.** Anthropic's `frontend-design` v1.1.1 was installed with local scope and its `SKILL.md` read from the plugin. It was not invoked through the Skill tool, because the session list was fixed. Design system: `docs/frontend/DESIGN_SYSTEM.md`.
- **Code** (commit `0ea8631`):
  - redesigned run and campaign reports;
  - `linuxforge coverage --html FILE`;
  - 45 new tests, among them 26 Playwright/axe browser tests (`make test-browser`);
  - `playwright` and `axe-playwright-python` added to `[dev]`.
- **Checks.**
  - 20 screenshots in `docs/frontend/screenshots/after/` (no overflow at 360/768/1280/1920 px).
  - axe-core: 0 violations on all 4 pages.
  - Contrast: 22 pairs, 0 below AA.
  - Two review passes.
  - Report: `docs/frontend/FRONTEND_REPORT.md`.
- **G7 on clean `0ea8631`** (`docs/day7/g7_verification_2026-12-09_r3.txt`):
  - 15 PASS, 5 CONDITION, 0 FAIL;
  - `make check` 1148/1148;
  - catalogue 36/36 and faults 5/5 re-run;
  - lab cycled twice;
  - artifacts rebuilt byte-identically and `docs/release/SHA256SUMS` updated (wheel `b9c69ca5`, sdist `98250682`).
- **Quick start** re-run on `0ea8631`: 12/12 (`docs/day7/quickstart_rerun_2026-12-09_r3.txt`). Earlier G7 and quick-start records kept unchanged.
- **Integration:** `main` fast-forwarded locally to the `day7/release` head, the commit that adds this entry. Nothing pushed, tagged or published.
- **Next exact task, only on owner instruction:**
  1. A11/A18 review and disposition against `0ea8631`;
  2. the release decision;
  3. A19/A20 (student);
  4. if approved: version 1.0.0, rebuild, re-run G7;
  5. tag, push or publish only with separate approval.

### Final 1.0.0 qualification checkpoint 2026-12-09 (recovery point)
- **Branch:** `day7/release`. **Final qualified source:** `502a959` (1.0.0).
- **Defects found and closed:**
  - FIN-DEF-001 (`36bee53`): release evidence logs tracked;
  - FIN-DEF-002 (`086ce87`): at least one mandatory assertion required;
  - FIN-DEF-003 (`2339fed`): overview evidence root redacted.
  Each has a regression test in `tests/regression/`.
- **A16:** the gate fix (`37d75da`) and its reconciliation.
- **Version:** promoted to 1.0.0 (`73f0014`). The SBOM was regenerated.
- **Review packages:** A11 and A18 in `docs/release/human_review/` (blank checklists, findings register and attestation).
- **Records** (all in `docs/release/final/`):

  | Record | File |
  |---|---|
  | Python 3.12/3.13/3.14 | `python_compat_1.0.0_2026-12-09_r2.txt` |
  | Quick start, 12/12 | `quickstart_1.0.0_2026-12-09_r2.txt` |
  | G7 r2: 16 PASS, 4 CONDITION, 0 FAIL; `make check` 1154/1154 | `g7_verification_1.0.0_2026-12-09_r2.txt` |
  | Coverage: line 95.82%, branch 90.32% | `coverage_1.0.0_2026-12-09.txt` |
  | Screenshots | `screenshots/` |
  | First 1.0.0 G7 on `d5980e6`, superseded by FIN-DEF-003 | `g7_verification_1.0.0_2026-12-09.txt` (kept) |

- **Final documents:**
  - `FINAL_1_0_0_ENGINEERING_REPORT.md`;
  - `FINAL_ACCEPTANCE_MATRIX.csv`;
  - `FINAL_*` (defects, tests, coverage, limitations, handovers, artifacts).
- **Review archive:**
  - built by `scripts/review_archive.sh` outside the tree (`dist/review/`);
  - manifest in `docs/release/final/review_archive_manifest.txt`;
  - commit and SHA-256 in `FINAL_RELEASE_ARTIFACTS.md`.
- **Integration:** `main` is fast-forwarded locally to the `day7/release` head. Nothing pushed, tagged or published.
- **Next exact task, only on owner instruction:**
  1. Hand the archive and its SHA-256 to independent reviewers for A11 and A18.
  2. Reproduce and fix any finding, with a regression test, then requalify G7.
  3. Student work on A19 and A20.
  4. Owner release decision. Any tag, push or publication needs separate approval.

## Checkpoint: AI-assisted A11/A18 review remediation (2026-12-09)
- **Input:** an AI-assisted review of the archive of `ce6235a`, stored locally in `review_inputs/` (git-ignored; never built or archived). It is not a human attestation.
- **Branch:** `day7/release`.
- **Fixes:**

  | Finding | Commit |
  |---|---|
  | LF-REV-001 (High): stdin written non-blocking under the deadline | `15e9c6b` |
  | LF-REV-002 (High): a type mismatch fails negative checks | `d1b077e` |
  | LF-REV-003 (Medium): `renameat2(RENAME_NOREPLACE)` | `0228443` |
  | LF-REV-004 (Low): ZIP-only verification and the handover kit | `e6ca7e5` |
  | Register and security docs | `9e6ebd5` |

- **Records** (in `docs/release/final/`):

  | Record | File |
  |---|---|
  | Python 3.12/3.13/3.14, 1138 passed + 21 structural skips each | `python_compat_1.0.0_2026-12-09_r3.txt` |
  | Quick start, 12/12 | `quickstart_1.0.0_2026-12-09_r3.txt` |
  | G7 r3 on `a4366b7`: 16 PASS, 4 CONDITION, 0 FAIL; `make check` 1196/1196 | `g7_verification_1.0.0_2026-12-09_r3.txt` |
  | Coverage: line 95.80%, branch 90.45% | `coverage_1.0.0_2026-12-09_r3.txt` |

  The G7 r2 records are kept and superseded.
- **Defects:** 60, all CLOSED (6 High).
- **Closure report:** `FINAL_REVIEW_FINDINGS_CLOSURE.md`.
- **New review archive:** built from the documents commit. Commit, tree and SHA-256 are in `FINAL_RELEASE_ARTIFACTS.md`. The handover kit is `bash scripts/review_archive.sh --kit dist/review`.
- **Next exact task, only on owner instruction:**
  1. Hand the NEW kit to independent human reviewers for A11 and A18.
  2. Student work on A19 and A20.
  3. Owner release decision. No tag, push or publication without separate approval.


## Checkpoint: human acceptance and release preparation (2026-12-09)
- **Scope:** documents only. No code, test, artifact or review-ZIP change. G7 was not repeated.
- **Identity:** `a4366b7` (G7 r3) → `4b0f4a0` (archive) → `3a7a0f5` differ only in documents and records. A fresh clone of `3a7a0f5` rebuilds byte-identical wheel `fa25afd0…` and sdist `9d9feb05…`. `SHA256SUMS` and `HANDOVER_SHA256SUMS` verify (`RELEASE_IDENTITY_VERIFICATION.md`).
- **Added:**
  - `FINAL_HUMAN_ACCEPTANCE_GUIDE.md`;
  - `INDEPENDENT_REVIEW_CHECKLIST.md`;
  - `HUMAN_REVIEW_RESULT_FORM.md` (blank, unsigned);
  - `PERSONAL_ACCEPTANCE_INSTRUCTIONS.md`;
  - `RELEASE_IDENTITY_VERIFICATION.md`;
  - `GUARDED_PUBLICATION_WALKTHROUGH.md` (not executed);
  - `FINAL_RELEASE_GATE_STATUS.md`.
- **Gates unchanged:** 16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL.
- **Next exact task, only on owner instruction:**
  1. Hand the kit and the three reviewer documents to the independent human reviewer(s).
  2. Owner completes A19 and A20.
  3. Owner decides on the presentation items in `FINAL_RELEASE_GATE_STATUS.md` §3.
  4. Any publication step only with explicit per-step authorization.

## Checkpoint: final correction, qualification and GitHub publication (2026-12-09)
- **Findings:** LF-REV-001..005 all confirmed fixed on current HEAD and re-checked. LF-REV-005 (`not_contains`) was fixed in `d1b077e` and is now registered. 61 defects, all CLOSED.
- **Docs:**
  - README: 1.0.0 figures and an AI-assistance disclosure.
  - CONTRIBUTING: the actual workflow; the Codex split is removed.
  - CI whitespace exemptions for verbatim records.
- **G7 r4 on the clean `c0f1e99`:** 16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL; `make check` 1196/1196; coverage 95.80% line, 90.45% branch; quick start r4 12/12.
- **Final packages:** wheel `241dcb4b…`, sdist `5b3e4338…` (built from `bde7860`); review ZIP of `46e7808`, `eca590ac…`.
- **Publication** (owner-authorized):
  - outgoing history scanned clean (107 commits; noreply commit e-mail);
  - `main` pushed to github.com/Aditya123130/LinuxForge, no force;
  - repository made PUBLIC;
  - hosted CI passed on 3.12, 3.13 and 3.14 (https://github.com/Aditya123130/LinuxForge/actions/runs/48352873833).
- **Not done:** no `v1.0.0` tag and no GitHub release. A11 and A18 (independent human review) are release blockers.
- **Next:**
  1. Human reviewers examine the `46e7808` kit.
  2. The owner completes A19 and A20.
  3. Then tag and release per `GUARDED_PUBLICATION_WALKTHROUGH.md` steps 7-8.
