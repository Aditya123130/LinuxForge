# Historical security and safety findings (internal)

All 61 defects found during development are listed, with root cause, correction commit and regression evidence, in `docs/traceability/DEFECT_CLOSURE_MATRIX.csv`. Every one is CLOSED.

They were found by:
- internal testing;
- internal self-review passes;
- gate runs.

None was found by an independent *human* reviewer. Four (LF-REV-001..004) came from a separate AI-assisted source review of the 1.0.0 archive (`ce6235a`). That review is not an attestation. Its findings and their closure are in `docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md` for the reviewer to re-inspect.

**Severity distribution:**

| Severity | Count |
|---|---|
| High | 6 |
| Medium | 20 |
| Low-Medium | 2 |
| Low | 33 |
| Critical | 0 |

**Prefixes:**

| Prefix | Meaning |
|---|---|
| D1-D7 | Found on that day |
| HRD | Days 1-5 hardening audit |
| FIN | Final 1.0.0 qualification |
| LF-REV | Separate AI-assisted A11/A18 review, remediated |

## High-severity findings (all closed)

| ID | Root cause | Why it mattered | Correction |
|---|---|---|---|
| D2-DEF-001 | `bash_lab_run` without a working directory ran scripts in the CLI's current directory | Lab scripts could have written outside the owned workspace | `2bc0329`: scripts always run in the owned workspace; `tests/unit/test_day2_operations.py::test_bash_lab_run_never_uses_the_callers_working_directory` |
| D3-DEF-001 | Generic cleanup selected containers by the ownership label alone | `linuxforge cleanup` would have removed the persistent Compose lab | `1315544`: both the ownership and per-run labels are now required (`backends/docker.py::list_owned`); test `tests/docker/test_default_lab.py::test_generic_cleanup_never_touches_the_compose_lab` |
| D4-DEF-001 | `lab_service_start` reported ok for a crash-looping service | Recovery could have claimed a broken lab restored (false PASS) | `6ae8f15`: start settles, re-checks the state and raises if the service is not stably running; `tests/unit/test_fault_operations.py::test_d4_def_001_crash_looping_service_is_not_reported_started` |
| D4-DEF-002 | Lab entrypoints deleted secrets on first start, and tini lacked CAP_KILL | Services were not restartable, so recovery could not work | `6ae8f15`: restart-safe entrypoints (secrets kept in a 0600 runtime location) and `KILL` added to the minimal capability set; FLT-01 PASS evidence, `tests/docker/test_fault_scenarios.py` |

## High and Medium findings from the AI-assisted review (closed)

| ID | Severity | Root cause | Correction |
|---|---|---|---|
| LF-REV-001 | High | `BoundedExecutor.run` wrote stdin with a blocking write before its deadline loop, assuming a 64 KiB pipe | `15e9c6b`: non-blocking stdin in the same selector loop and under the same deadline as the output |
| LF-REV-002 | High | `not_equals`/`not_contains` returned the negation of a type-guarded match, so a mismatch passed | `d1b077e`: a type mismatch fails every comparison |
| LF-REV-003 | Medium | `Workspace.rename` used `os.stat` and then `os.rename` (TOCTOU) | `0228443`: `renameat2(RENAME_NOREPLACE)`, with no replacing fallback |

## Security-relevant Medium findings

| ID | Summary |
|---|---|
| HRD-001 | EPERM from `killpg` on a reused group crashed cleanup |
| HRD-003 | Workspace append hung on a FIFO (now `O_NONBLOCK`) |
| HRD-004 | Stale-workspace marker read could hang on a FIFO and was unbounded |
| HRD-005 | Stale cleanup crashed on a mode-0000 directory |
| HRD-008 | Deeply nested JSON crashed `verify-evidence` |
| HRD-009 | Duplicate JSON keys were accepted (verifier/reader disagreement) |
| HRD-010 | Manifest status could contradict `result.json` and still verify |
| HRD-025 | Rich markup and ESC sequences from evidence reached the terminal |
| FIN-DEF-001 | Release bundle logs were git-ignored, so a clean clone could not verify the representative evidence |
| FIN-DEF-002 | A definition with only optional assertions could report PASS while its only check failed |
| FIN-DEF-003 (Low) | The overview page printed an evidence root outside the home directory verbatim, so a user or host name in that path was not redacted |

## Reproducing the final-campaign findings

**FIN-DEF-001.** On `34aa28d` (before the fix):

```bash
git clone --no-local . /tmp/c && cd /tmp/c && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.lock && .venv/bin/pip install -q -e . --no-deps && .venv/bin/linuxforge verify-evidence docs/evidence/runs/*/
```
- Before the fix: verification fails because `stdout.log` and `stderr.log` are missing.
- After the fix: `tests/regression/test_tracked_evidence_complete.py` passes.

**FIN-DEF-002.** Write a definition whose only assertion is `mandatory: false` and fails.
- On `37d75da`: it reports PASS.
- From `086ce87`: it is refused at load with "an experiment needs at least one mandatory assertion".
- Tests: `tests/regression/test_status_needs_a_mandatory_check.py`.

The reviewer is asked to judge whether these corrections are complete, and whether related variants remain open.
