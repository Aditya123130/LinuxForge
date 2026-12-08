# LinuxForge 1.0 — Day 1 Execution Plan

**Not started.** Day 1 begins only after the owner approves the Phase 0 gate. Goal: gate **G1** — install, list,
execute one real experiment and inspect its evidence (MDP p.19), built on the safety core.

## Preconditions
| # | Precondition | State |
|---|---|---|
| P1 | Phase 0 approved | Pending |
| P2 | First commit of Phase 0 baseline approved (identity is set locally) | Pending |
| P3 | Project `.venv` with validated dependencies | Done (Phase 0) |
| P4 | Docker access mode decided | Pending — **not required for G1**; the Docker backend reports BLOCKED until resolved |
| P5 | No privileged action required | Day 1 needs no sudo |

## Work plan
| # | Task | Output | Requirements | Done when |
|---|---|---|---|---|
| 1 | Commit Phase 0 baseline on `main` (after approval); create `day1/core` branch | commit | PKG-08/09 | `git log` shows baseline; nothing pushed |
| 2 | `pyproject.toml` (hatchling or setuptools, `requires-python >=3.12`, deps with lower bounds, `linuxforge` console script), `src/linuxforge/__init__.py`, `__main__.py`, `requirements.lock` (from validated venv), `Makefile` (`test`, `lint`, `ci`) | installable package | PKG-01, 04, 11 | `pip install -e .` in fresh venv exits 0 |
| 3 | `core/models.py`: Experiment, Step, Assertion, RunResult, Status enum (6 statuses), pydantic `extra="forbid"`, frozen | models | CORE-002, 013 | unit tests for valid/invalid documents |
| 4 | `core/schema.py`: `yaml.safe_load`, size limit, ID pattern `EXP-\d{3}`, load directory of definitions | loader | CORE-001, 002; NEG-02 | malformed YAML, unknown field and `!!python` tag rejected |
| 5 | `core/registry.py`: decorator registry with side-effect class (`read_only`/`workspace`/`lab`/`vm`); validation rejects unknown ops and ops not allowed for the backend | registry | CORE-006, 017; NEG-01 | unknown op rejected at validation, before execution |
| 6 | `core/executor.py`: argv-only `subprocess.run`, minimal env, monotonic deadline, output cap, process-group kill on timeout | safe executor | CORE-007, 008; SAFE-02; NEG-09 | tests: timeout → TIMEOUT, cap truncation recorded, metacharacters passed literally |
| 7 | `core/workspace.py`: owned workspace (ADR-04), realpath confinement, `O_NOFOLLOW`, ownership ledger | workspace | SAFE-01; NEG-03, 04 | traversal and symlink-escape tests fail closed |
| 8 | `core/lifecycle.py`: LOAD→…→FINAL STATUS, cleanup in `finally` + SIGINT/SIGTERM, status precedence, dry run | lifecycle | CORE-011…014 | tests: cleanup after exception; dry run invokes no side-effect handler; failed cleanup → FAIL |
| 9 | `core/capabilities.py` + `backends/native.py` + `backends/docker.py` (detect CLI, API access, rootless/rootful; BLOCKED with reason if inaccessible) | backends | CORE-003, 005, 018, 019 | `doctor` shows Docker as BLOCKED today with the permission reason |
| 10 | Handlers: `read_os_release`, `read_uname`, `create_owned_file`, `set_file_mode`, `remove_owned_file`; assertions `equals`, `regex`, `file_mode`, `exit_code` | first handlers | SYS-001, 002; FS-007 | handler unit tests |
| 11 | `core/evidence.py`: run ID, bundle per ADR-09, redaction (ADR-12), `SHA256SUMS`, verify | evidence | EVD-001…007, 012…014 | tamper test fails verification; redaction test |
| 12 | `cli.py`: `--help`, `--version`, `doctor`, `list`, `inspect`, `run [--dry-run] [--json]`, `verify-evidence`, `cleanup`; exit codes (ADR-10) | CLI | CLI-01…05, 07, 10, 16, 17, 19, 20 | CliRunner tests per command |
| 13 | Definitions `experiments/system/EXP-001.yaml`, `EXP-002.yaml`, `experiments/filesystem/EXP-009.yaml` | 3 experiments | EXP-001, 002, 009 | each PASS natively with evidence |
| 14 | G1 verification + gate report in `PROGRESS_TRACKER.md`; `build_matrices.py` statuses updated for verified items | gate report | GATE-G1 | all G1 checks below pass |

Out of Day 1 scope (deliberately): history/SQLite (Day 2), suites (Day 2), lab up/down (Day 3), HTML report (Day 5).

## G1 verification script (to be run and recorded verbatim)
```bash
python3 -m venv /tmp/lf-g1 && /tmp/lf-g1/bin/pip install -e .
/tmp/lf-g1/bin/linuxforge --version
/tmp/lf-g1/bin/linuxforge list
/tmp/lf-g1/bin/linuxforge run EXP-001 --dry-run
/tmp/lf-g1/bin/linuxforge run EXP-001
/tmp/lf-g1/bin/linuxforge verify-evidence evidence/<run-id>
/tmp/lf-g1/bin/linuxforge doctor
.venv/bin/pytest -q
```
(`/tmp/lf-g1` stands for a throwaway directory; the agent uses its scratchpad.)

**G1 passes** only if every check in `ACCEPTANCE_CRITERIA.md` §3 (G1 row) holds. If Docker access is still
unresolved at the end of Day 1, G1 can still pass; R-01 escalates to a Day 2 blocker.

## Time boxes (≈9 h)
Tasks 1–2: 0.75 h · 3–5: 1.5 h · 6–8: 2.5 h · 9–10: 1.25 h · 11: 1 h · 12–13: 1.25 h · 14: 0.75 h.
If behind at the 6 h mark: drop EXP-009 and `inspect`, keep safety tests.
