# Test, benchmark and evidence strategy

The counts in section 1 are the planning targets. Current commands are in [Development](development.md#tests).

Sources: MDP p.10 (benchmarks, evidence), p.17 (validation, negative tests, CI), p.23 (verification honesty).

## 1. Test levels
| Family | Stretch count (MDP) | Directory | Runs where | Focus |
|---|---|---|---|---|
| Unit | 50 | `tests/unit/` | anywhere, no privileges, no Docker | Schema, registry, assertions, timers, serialization, redaction, evidence hashing |
| Integration | 30 | `tests/integration/` | native (A) always; Docker (B) when capability present | Real commands, containers, services, reports |
| Security | 25 | `tests/security/` | anywhere | Unsafe inputs, isolation, resource limits, secrets |
| Recovery | 20 | marker `recovery` | native + Docker | Success, failure, timeout, interruption, cleanup |
| Regression | 15 | `tests/regression/` | anywhere | One test per fixed defect (first: PH0-DEF-001, already covered by `docs/history/phase0/test_env_probe.sh`) |
| Packaging / CLI | 10 | `tests/` (marker `cli`) | fresh venv | Install, help, errors, exit codes, artifacts |

Totals: minimum 70, target 120, stretch 150+ meaningful tests (definition: `docs/release/qualification/ACCEPTANCE_CRITERIA.md` §2).

**Markers:** `unit`, `integration`, `docker`, `vm`, `security`, `recovery`, `regression`, `cli`, `slow`. Tests
needing a missing capability **skip with the reason** (reported as skipped, never as passed). `vm` tests never run
in CI; they are run manually and reported separately (TST-12).

## 2. Negative tests (MDP p.17; NEG-01…11)
Each must fail closed with a specific error: unknown operation · malformed YAML · `!!python` tags · unknown fields ·
path traversal (`../`) · symlink escape from workspace · terminating a PID not owned by the run · physical-disk or
`/mnt/c` target · unbounded workload (no timeout/limit) · privileged container request · shell metacharacters in
arguments (must be passed literally, never interpreted) · secrets appearing in logs · missing cleanup step. Plus:
failed recovery cannot yield PASS; failed cleanup cannot yield PASS; interrupted run performs cleanup; repeating a
run gives the same status (repeatability).

## 3. Tooling
`pytest` + `pytest-cov` + `pytest-timeout` (default 60 s per test), `ruff` (lint + format), `mypy` (core package,
strict on `core/`), `shellcheck` (via `shellcheck-py`) + `bash -n` for every script, Typer `CliRunner` for CLI tests,
`python -m build` + fresh-venv install for packaging. Coverage target: ≥85 % line coverage of `core/` (reported, not
a substitute for critical-path tests).

## 4. Continuous integration (TST-11…14)
`.github/workflows/ci.yml` runs on Python 3.12, 3.13 and 3.14: lint and format, mypy, ShellCheck, the matrix check, all
tests that need neither Docker nor a VM, and a package build with a clean install. Docker, KVM and VM tests cannot run on
hosted runners, so they are absent there, not faked. `make ci` runs the same steps locally.

## 5. Benchmark methodology (BM-01…10)
- Environment record per campaign: OS, kernel, CPU model, RAM, WSL version, Docker mode (rootless/rootful), dependency versions, LinuxForge commit, configuration.
- 3 warm-up runs (discarded but logged) + 30 measured trials; every trial stored, including failures.
- Timing: `time.monotonic_ns()` only; wall-clock UTC only for labels.
- Report median, min, max and P95 (nearest-rank on 30 observations); never headline P99.
- Recovery campaigns record separately: fault confirmation, detection, verified restoration, cleanup. Downtime is the observed interval bounded by probe resolution, and the resolution is stated.
- CPU and RSS of LinuxForge measured via `/proc/self/stat` / `resource.getrusage`; method stated in the report.
- Results describe this environment only; no production or cross-host extrapolation.
- Minimum campaigns: BENCH-01 execution overhead, BENCH-03 process recovery, BENCH-06 file restoration (all class A, no Docker dependency).

## 6. Evidence preservation (EVD-001…015)
- One bundle per run: `evidence/<run-id>/` with the MDP p.10 file set and `SHA256SUMS` (missing items recorded explicitly as not applicable).
- `linuxforge verify-evidence` recomputes all hashes and validates `manifest.json` fields.
- Run evidence is git-ignored. Only the redacted examples in `docs/evidence/` are tracked.
- Gate reports in `docs/history/development/PROGRESS_TRACKER.md` cite the run IDs that justify each claim.
- Phase 0 evidence lives in `docs/history/phase0/` with `docs/history/phase0/SHA256SUMS`; historical files are never overwritten (new probes use dated filenames).

## 7. Defect handling
Defects are recorded in `docs/history/development/PROGRESS_TRACKER.md` as `DEF-<n>` with severity (critical / high / medium / low), safety
flag, reproduction, fix commit and regression test ID. Critical or high safety defects block the next gate (G6, A10, A11).
