# LinuxForge 1.0 — Day 4 Final Report (gate G4)

Date: 2026-12-08 · Branch: `day4/faults` · Gate record: `docs/day4/g4_verification_2026-12-08.txt`.

All review statements in this report come from a separate **internal self-review pass** by Claude Code, the sole engineering agent (owner decision A10). They are not an independent or external review.

## 1. Executive summary

**G4: PASS.** Every G4 condition from `ACCEPTANCE_CRITERIA.md` holds. `scripts/g4_verify.sh` re-executed them on the clean commit `458f312` and exited 0 (12 checks, all PASS):

| G4 condition | Result | Proof |
|---|---|---|
| ≥5 fault scenarios VERIFIED with separated confirmation/detection/restoration/cleanup timings | FLT-07, FLT-06, FLT-02, FLT-10 and FLT-01 all PASS. Each bundle passes `verify-evidence` and has all four timings in `recovery.json` and `metrics.csv` | Suite run `20261208T121527Z-76e43568` (gate record §4); class A scenarios repeated twice more (§5) |
| Failed recovery → FAIL (test) | Recovery that never restores health gives FAIL, and cleanup still restores | `test_recovery_failure_is_fail_and_cleanup_still_restores` |
| Failed cleanup → FAIL (test) | FAIL even when recovery succeeded | `test_cleanup_failure_is_fail_even_after_recovery` |
| Interrupted run cleaned up (test) | An interrupt during detection gives ERROR (interrupted), and cleanup restores the target | `test_interrupt_during_detection_is_error_and_cleanup_restores` |

**Not done and not claimed:**

- FLT-03 (CPU load), FLT-04 (memory load), FLT-05 (disk fill), FLT-08 (netem delay) and FLT-09 (resolver interruption) are **not implemented**. They stay `planned` in `linuxforge fault --list`.
- The Day 2/3 carry-over, package install/remove in a networked disposable container (U4-15), was **not done**.
- No benchmark campaign has run yet; that is Day 5. Recovery timings are recorded per run, but they are **not** a benchmark (no warm-up, no distribution, too few repetitions).
- Nothing was pushed, tagged or published. Hosted CI has **not run**.

## 2. What was built

| Area | Files | Notes |
|---|---|---|
| Recovery engine | `core/recovery.py`; phase `RECOVERY` in `core/lifecycle.py` | Phases: baseline → health → inject + confirm → detect (polled) → recover attempts (bounded) → verify; cleanup is done by the lifecycle (REC-011/012). The record is filled in place, so an interrupt keeps what was measured. Only expected errors (`OperationError`, `SafetyViolation`, `OperationTimeout`, `OSError`) count as "unhealthy"; a handler bug stays an ERROR |
| Schema | `core/schema.py` (`RecoverySpec`, `resolve_recovery`) | IDs are `FLT-NN`, and a recovery block is allowed on FLT IDs only. The probe must be read-only or flagged `probe=True`. The fault must change state and return `confirmed`. The recovery action must change state and must not be a probe. A `lab`-class fault needs a cleanup step. `max_attempts` ≤ 5, with bounded poll and timeouts. Reserved step IDs: `baseline`, `fault`, `detected`, `restored`, `recovery` |
| Registry | `OperationSpec.probe` | Marks workspace-class operations that never mutate (`ws_sha256`, `ws_stat`, `ws_probe_access`, `proc_tcp_probe`); checked at registration |
| Operations | `operations/faults.py` (14) | **Files:** `ws_snapshot`, `ws_restore` (O_NOFOLLOW, O_NONBLOCK, owned regular file), `fault_file_modify`, `fault_file_chmod`. **Responder:** `proc_listen` (`nc -l -k 127.0.0.1 <port>`, port 19000–19499, argv fixed in code), `proc_tcp_probe`, `fault_proc_kill` (identity-checked SIGKILL, reaped, retired), `proc_replace`. **Default lab:** `fault_lab_stop` and `lab_service_start` (web, ssh or dns only; label-verified). **Run container:** `fault_ctr_stop`, `ctr_start`, `ctr_health`, `ctr_sha256` (never start a container). The closed registry has 93 operations |
| Scenarios | `experiments/faults/FLT-01, 02, 06, 07, 10.yaml` | Suites `faults` (class A) and `day4`; suite members may now be FLT IDs |
| CLI (CLI-11) | `linuxforge fault FLT-ID \| --list [--dry-run --json --evidence-dir]` | Shares the `run` path. The `run`/`fault` JSON carries the recovery summary. The dry-run plan lists probe, fault, recover and verify |
| Evidence (EVD-009) | `recovery.json`, `metrics.csv` | Limits, probe, per-phase offsets and durations, attempts, timings, cleanup verified/problems, run status |
| Lab images | `laboratories/docker/lab-{web,ssh,db}/entrypoint.sh`, `compose.yaml` | Restart-safe entrypoints; `CAP_KILL` for tini on db, dns and web (see D4-DEF-002) |
| Gate script | `scripts/g4_verify.sh` | Isolated `XDG_STATE_HOME`; refuses to start if any LinuxForge container or network exists; residue check covers lab and run containers and owned responders |

## 3. Scenario verification (gate suite run `20261208T121527Z-76e43568`, lab `20261208T121515Z-83cf336e`)

| Scenario | Fault → detection → recovery → verification | Confirm | Detect | Restore | Cleanup |
|---|---|---|---|---|---|
| FLT-07 file checksum (A) | A line is appended to an owned file; the SHA-256 probe differs from the baseline; the file is restored from the run-owned snapshot; the checksum equals the snapshot | 0.5 ms | 6.9 ms | 7.3 ms | 0.5 ms |
| FLT-06 permissions (A) | Mode 0644 → 000; the kernel refuses open for read and write; chmod back to 0644; mode is 0644 and content is unchanged | 0.2 ms | 0.1 ms | 0.2 ms | 0.3 ms |
| FLT-02 owned process (A) | The responder is SIGKILLed (exit −9) and the port refuses connections; a replacement starts on the same port and accepts; its PID differs from the baseline PID | 1.4 ms | 0.4 ms | 52.1 ms | 1.4 ms |
| FLT-10 owned container (B) | The run's lab container is stopped; `exec` fails; the container is started again; exec works as uid 0 and the file under `/lab` has the same SHA-256 as before the fault. Cleanup removes the container | 220.4 ms | 98.2 ms | 525.1 ms | 431.9 ms |
| FLT-01 lab web service (B) | `linuxforge-web-1` is stopped; the HTTPS probe fails (connection refused). The service is started; HTTPS answers 200 with a certificate verified against the lab CA and the same body as at baseline; the registry API works. Cleanup ensures web is running | 734.0 ms | 1.2 ms | 2116.8 ms | 127.5 ms |

What the timings mean:

- **Confirm:** the fault operation itself, including verifying its own effect.
- **Detect:** from confirmation to the first unhealthy probe.
- **Restore:** from the first recovery invocation until health checks pass again.
- **Cleanup:** the lifecycle's CLEANUP→FINALIZED phase.

Every scenario recovered on the first attempt.

After FLT-01, all five lab containers were running and EXP-034 passed through the restarted web service. The class A suite ran two more times with the same outcome. Timings repeated closely: every class A timing stayed within 1.2 ms across the three runs (FLT-02 restoration 51.9–52.1 ms, mostly the 50 ms listener poll). The leak scan found no key, certificate, password, hostname or username in the bundles. The final residue was 0 lab containers, 0 networks, 0 run containers and 0 owned responders.

## 4. Tests and quality gates (executed locally, 2026-12-08)

| Gate | Result |
|---|---|
| `make check` on the gate commit | exit 0. **705 collected / 705 passed / 0 failed / 0 skipped**. Coverage 88% (`operations/faults.py` 93%) |
| Cases per marker (some cases carry more than one marker) | unit 333, integration 216, security 178, docker 35, cli 44, regression 9, recovery 18 |
| Recovery tests (TST-04) | 17 engine tests (synthetic registry: full PASS, retry, failure, undetected, probe error, unconfirmed, unhealthy baseline, cleanup failure, interrupt, failed setup, schema rules); 22 fault-operation unit tests; FLT-10 docker test; FLT-01 inside the default-lab docker test |
| Docker tests | Run against the real rootless daemon, not skipped |
| Hosted CI | **NOT RUN** (push not authorized) |

## 5. Safety

- **Owned targets only.** Every fault acts only on something the run owns (workspace files, its own responder, its own container) or on one of three default-lab services, after checking both lab labels. The DB and the client cannot be faulted.
- **Constrained parameters.** Modes come from an allow-list; the appended line has a strict character pattern; no command, PID, path outside the workspace, or port can be supplied from YAML.
- **No PID reuse risk.** A killed process is reaped, removed from the executor ledger and *retired*. Retired processes are never signalled again (unit test with `os.kill`/`killpg` trapped).
- **Loopback only.** The responder binds 127.0.0.1 only, on ports outside the lab's 18000–18998 range.
- **Lab cleanup.** Starting the web service is also a mandatory cleanup step of FLT-01, so a failed recovery cannot leave the lab broken unnoticed. A failed cleanup makes the run FAIL.
- **Images and Docker.** Lab images keep `cap_drop: ALL`. Only `KILL` was added, for tini on db, dns and web; it is in the compose test's allow-list and needs no privilege on the host. Rootless context only, no sudo, no prune, no host network, firewall, account or storage change.

## 6. Defects (found by the internal review pass or by honest FAIL results, all fixed)

| ID | Severity | Defect | Fix | Regression test |
|---|---|---|---|---|
| D4-DEF-001 | High (integrity) | `lab_service_start` returned ok when the container was "running" only for a moment before crash-looping. FLT-01 cleanup then reported "verified" while the lab was broken | After reaching running, it waits `SETTLE_SECONDS`, checks again, and raises `OperationError` with the last log line | `tests/unit/test_fault_operations.py::test_d4_def_001_crash_looping_service_is_not_reported_started` |
| D4-DEF-002 | High (lab) | The first FLT-01 run FAILed honestly: a stopped web service could not restart. Its entrypoint had deleted the server key from `/run/lab-in` on first start, and tini could not forward SIGTERM without `CAP_KILL`. The ssh and db entrypoints had the same first-start assumption | Restart-safe entrypoints (install on first start, reuse afterwards); `KILL` in `cap_add` for db, dns and web; images rebuilt | FLT-01 in `tests/docker/test_default_lab.py`; gate §4 |
| D4-DEF-003 | Medium (design) | A probe-flagged operation was accepted as the recovery action, so "recovery" could be a no-op; the rule "probe must be read-only" also rejected the native workspace probes | `OperationSpec.probe`; recovery and fault actions may not be probes; probes may be read-only or `probe=True` | `test_invalid_fault_definitions_are_rejected` |
| D4-DEF-004 | Low | `Workspace.replace_content` could block on a FIFO swapped in by another same-user process | `O_NONBLOCK` (no effect on regular files) plus the regular-file check | Symlink case: `test_restore_refuses_symlink_target` |

**Other review notes (no change needed):**

- `proc_tcp_probe` on a retired responder may connect to an unrelated listener that took the port. That would hide the fault (FAIL by "undetected"), never fake a recovery.
- `proc_listen` needs OpenBSD-style `nc` (`-l -k`). Without it, the operation reports an error rather than passing.
- `run --all` runs EXP experiments only. Fault scenarios run through `linuxforge fault` or the `faults`/`day4` suites.

## 7. Requirements status (generator; `--check` OK)

- **Requirements:** 201 VERIFIED, 20 IN_PROGRESS, 6 IMPLEMENTED, 11 DONE, 6 BLOCKED, 165 NOT_STARTED (409 total).
- **Syllabus trace:** 59 VERIFIED, 9 IN_PROGRESS, 122 NOT_STARTED (unchanged; the fault scenarios map to no new syllabus rows).
- **Newly VERIFIED:**
  - FLT-01/02/06/07/10;
  - REC-001…012;
  - EVD-009;
  - CLI-11;
  - TST-04/09/10;
  - SUB-S09;
  - GATE-G4 DONE.
- **Partial (IN_PROGRESS):** SUB-S08 (5 of 10 fault scenarios).

## 8. Release-target tracking (verified only)

| Metric | Now | MIN / TGT / STR |
|---|---|---|
| Experiments verified | 34 (FLT scenarios are counted separately) | 30 / 45 / 60 |
| Bash scripts verified | 25 | 15 / 25 / 25 |
| Fault scenarios verified | **5** (FLT-01, 02, 06, 07, 10) | 5 / 8 / 10 |
| Tests passing | 705 | 70 / 120 / 150+ |
| Benchmarks | 0 | 3 / 5 / 8 |
| Backends in use | 2 (native, rootless Docker); VM qualified for boot only | 2 / 2 / 3 |

## 9. Decision and handover

**G4 PASS. Day 4 is integrated into `main` locally by fast-forward.** The hash is recorded in `PROGRESS_TRACKER.md`.

**Day 5 (`MASTER_EXECUTION_PLAN.md`, G5):**

- benchmark campaigns (≥3, with raw data), which can reuse the recovery timings of the FLT scenarios as one campaign;
- HTML report with escaped content;
- feature freeze entry;
- traceability regenerated with real statuses.

**Carried items:**

- FLT-03/04/05/08/09 (optional; FLT-08 and FLT-09 fit the default lab);
- EXP-021…026 need the owner's storage authorization;
- SEC-004 needs a guided su-to-root demonstration;
- CORE-004 needs re-evaluation;
- package install/remove (U4-15);
- EXP-037…042 (descope ladder).
