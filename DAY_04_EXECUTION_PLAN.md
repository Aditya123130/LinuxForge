# LinuxForge 1.0 — Day 4 Execution Plan (G4)

Branch `day4/faults`, created from `main` at `b5be69b` (G3 integrated). Scope comes from `MASTER_EXECUTION_PLAN.md` (the Day 4 row), `ACCEPTANCE_CRITERIA.md` G4 and MDP p.8 (FLT-01…10, REC-001…012).

Claude Code is the sole engineering agent (A10). Reviews are internal self-review passes.

## G4 (from `ACCEPTANCE_CRITERIA.md`)

- At least 5 fault scenarios VERIFIED, with confirmation, detection, restoration and cleanup timings recorded separately.
- A failed recovery gives FAIL, and a failed cleanup gives FAIL (tests).
- An interrupted run is cleaned up (test).

## Design (within ADR-03/05/09; no architectural change)

| Topic | Decision |
|---|---|
| Definitions | A fault scenario is a catalogue definition with ID `FLT-NN` in `experiments/faults/`. It uses the experiment schema plus a mandatory strict `recovery:` block (only FLT definitions may have one). It runs through the same lifecycle: validation, preflight, owned resources, evidence and cleanup. CLI: `linuxforge fault FLT-ID` (also `--list`, `--dry-run`, `--json`). Deviation from the MDP layout: the plan names a top-level `fault_scenarios/`; scenarios live in the catalogue so that one loader, one packager and one evidence path serve both. This is recorded under PKG-01 |
| Phases (REC-001…012) | 1. `operations` set up owned targets. 2. **Baseline** (REC-001): the functional probe runs and its outputs are kept as `baseline`. 3. **Health** (REC-002): the `healthy` checks must pass before anything is injected; otherwise ERROR and nothing is injected. 4. **Inject + confirm** (REC-003): the fault operation must verify its own effect and return `confirmed: true`; otherwise FAIL. 5. **Detect** (REC-004/005): the probe is polled until it reports unhealthy, bounded by `detect_timeout_seconds`; not detected gives FAIL. 6. **Recover** (REC-006/007/008): the recovery operation runs, then the probe is polled until healthy, up to `max_attempts` (≤ 5) each bounded by `restore_timeout_seconds`; not restored gives FAIL. 7. **Verify** (REC-009/010): functional health (the probe), then `verify` steps and assertions that compare restored outputs with the baseline (integrity). 8. **Cleanup** (REC-011/012): the cleanup steps restore the original test configuration, and the existing verified cleanup applies; a failed cleanup gives FAIL |
| Timings | `confirmation_s` (inject through self-confirmation), `detection_s` (fault confirmed → first unhealthy probe), `restoration_s` (first recovery call → healthy), `cleanup_s` (cleanup phase). Each attempt is recorded. All timings come from the monotonic clock and go to `recovery.json` and `metrics.csv` |
| "Restart is not proof" | Health probes are read-only *functional* operations (an HTTPS body with the verified certificate, a TCP response from the replacement process, file access, the checksum). A process or container being "running" is never the health signal |
| Assertions | They may reference setup and verify steps, plus the reserved outputs `baseline`, `fault`, `detected`, `restored` and `recovery` |
| Interrupts | The existing signal guard applies. SIGINT/SIGTERM during any recovery phase gives ERROR (interrupted), and cleanup runs anyway, restoring the lab service or container and reaping processes |

## Mandatory scenarios (minimal path first)

| FLT | Class | Target | Fault (self-confirmed) | Detection probe | Recovery | Integrity |
|---|---|---|---|---|---|---|
| FLT-07 | A | owned workspace file | `fault_file_modify` appends a line (the SHA-256 changes) | `ws_sha256` against the baseline | `ws_restore` from a run-owned snapshot (`ws_snapshot`) | restored SHA-256 equals the baseline |
| FLT-06 | A | owned workspace file | `fault_file_chmod` sets mode 000 | `ws_probe_access` (readable/writable) | `ws_chmod` back to 0644 | mode and SHA-256 equal the baseline |
| FLT-02 | A | owned loopback responder (`nc -lk 127.0.0.1:<port>`) | `fault_proc_kill` sends SIGKILL to the owned process (identity-checked) and reaps it | `proc_tcp_probe` (TCP connect on its port) | `proc_replace` starts a replacement on the same port | new PID differs from the baseline; same port responds |
| FLT-01 | B | default lab `web` service | `fault_lab_stop` (`docker stop` of `linuxforge-web-1`, label-verified) | `lab_https_get` (verified certificate + body) | `lab_service_start` | body and certificate CN equal the baseline; registry still answers |
| FLT-10 | B | this run's lab container | `fault_ctr_stop` | `ctr_health` (exec works in the container; it never auto-starts it) | `ctr_start` | a file created before the fault is unchanged (SHA-256) |

FLT-03/04/05 (CPU/memory load, filling a tiny filesystem) and FLT-08/09 follow only if time allows. SELinux/firewalld (EXP-049…052) stay class C: VM or guided.

## Work packages

| # | Task | Done when |
|---|---|---|
| 1 | Schema `recovery:` block, FLT IDs, catalogue `faults/`, fault catalogue listing | Unit tests for schema rules (reserved names, probe read-only, fault outputs `confirmed`, refs) |
| 2 | Recovery engine `core/recovery.py` plus lifecycle integration and evidence (`recovery.json`, `metrics.csv`) | Tests with test-registry operations: PASS path; recovery failure → FAIL; detection failure → FAIL; unhealthy baseline → ERROR (nothing injected); cleanup failure → FAIL; interrupt during detection → ERROR, cleaned up |
| 3 | Fault and recovery operations (native: file, chmod, process; docker: lab service, run container) | Unit/docker tests; closed-set allowlist test updated |
| 4 | FLT-07, 06, 02, 01, 10 definitions; CLI `fault` | PASS with verified evidence |
| 5 | Review pass, `scripts/g4_verify.sh` and record, report, matrices, integration | G4 PASS |

## Safety rules for Day 4

- Faults act only on run-owned files and processes, the run's own container, or the LinuxForge default lab (label-verified). Nothing on the host is stopped, killed or changed.
- Every fault has a bounded duration: the detection and restore timeouts, plus the experiment timeout.
- Cleanup always restores the original configuration; for example, a stopped lab service is started again even when recovery failed.
- No sudo, no host network/firewall/account/storage change, no prune.
