# LinuxForge 1.0 — Architecture

Status: **proposed** (Phase 0 review of MDP sections 03, 11, 13). Nothing is implemented. Decisions marked
**ADR** are proposed defaults for Day 1. Items marked **PCR** change the master plan and need explicit approval.

## 1. Review of the proposed architecture
The MDP's seven layers (hardware → OS → backends → adapters → engines → orchestration → interface, p.4) and lifecycle
are sound for a small tool. The review found these technical risks and responses:

| # | Finding | Response |
|---|---|---|
| AR-1 | Seven layers can become seven class hierarchies; too heavy for seven days | Layers are **package boundaries**, not inheritance trees. Plain functions + small dataclasses/pydantic models |
| AR-2 | "Registered handlers only" × 60 experiments risks ~100 bespoke handlers | ~25 **parametrised** handlers (e.g. `file_mode`, `create_owned_file`, `lab_exec`) with typed, validated arguments; experiments compose them in YAML |
| AR-3 | Docker backend needs to run lab commands without becoming "arbitrary shell from YAML" | `lab_exec` takes an **argv list** (never a shell string), runs only inside a container carrying LinuxForge ownership labels, with timeout and output cap. The container is the isolation boundary; host argv is fixed in code |
| AR-4 | Native backend "inspection-only except owned workspace" needs a precise definition | ADR-04 workspace rules; native handlers are tagged `read_only` or `workspace`; anything else is rejected at registry load |
| AR-5 | Docker daemon access is root-equivalent (MDP p.18) | PCR-04: rootless Docker by default |
| AR-6 | Benchmarks on WSL are noisy (Hyper-V scheduling, clock adjustments) | Monotonic clocks, stated environment, no cross-machine claims (BM-01…10) |
| AR-7 | Evidence may leak host identity (hostname contains a personal name) | Redaction in the evidence writer, tested (EVD-006, SAFE-09) |
| AR-8 | VM backend could balloon into a "full VM manager" (excluded by MDP p.3) | VM backend 1.0 = capability probe + guided procedure + optional SSH execution of registered handlers (stretch, approval-gated). No VM lifecycle orchestration |
| AR-9 | Image pulls need network; demo may be offline | Pre-pull pinned images; `doctor` reports missing images as BLOCKED, not FAIL |

## 2. Layers → packages
| MDP layer | Package (`src/linuxforge/`) | Responsibility |
|---|---|---|
| 7 Interface | `cli.py`, `reporting/` | Typer CLI, Rich output, `--json`, static HTML report (Jinja2 autoescape) |
| 6 Orchestration | `core/schema.py`, `core/registry.py`, `core/capabilities.py`, `core/suites.py` | YAML → models, handler registry, capability detection, suite selection |
| 5 Engines | `core/executor.py`, `core/lifecycle.py`, `core/assertions.py`, `faults/`, `recovery/`, `benchmarking/`, `core/evidence.py`, `core/history.py` | Safe subprocess, lifecycle state machine, assertions, fault/recovery, timing, evidence, SQLite history |
| 4 Adapters | `system/`, `filesystem/`, `networking/`, `services/`, `security/`, `automation/` | Registered operation handlers grouped by domain |
| 3 Backends | `backends/native.py`, `backends/docker.py`, `backends/vm.py` | Where a handler runs: host (A), lab container (B), VM (C) |
| 2–1 OS / hardware | — | Observed, never modified on the host |

## 3. Lifecycle
```
LOAD → VALIDATE → CAPABILITY CHECK → PREPARE → EXECUTE / FAULT → ASSERT → RECOVER → CLEANUP → EVIDENCE → FINAL STATUS
                     │ missing capability ─────────────────────────────────────────┐
                     └──────────────────────────────────────────────→ BLOCKED (cleanup + evidence still written)
```
- `CLEANUP` runs in a `finally` block and from SIGINT/SIGTERM handlers; a second signal aborts cleanup but records it.
- Status precedence (worst wins): `ERROR` > `TIMEOUT` > `FAIL` > `BLOCKED` > `SKIP` > `PASS`. A failed cleanup or failed recovery forces at least `FAIL` (MDP p.4, p.17). `PASS` requires all mandatory assertions and cleanup verification.
- Dry run stops after `CAPABILITY CHECK` and prints the plan; no handler with side effects is invoked (tested).

## 4. Architecture decisions (proposed)
| ADR | Decision | Rationale |
|---|---|---|
| ADR-01 | Python `>=3.12`; Typer + Rich; pydantic v2 (`extra="forbid"`, frozen models); PyYAML `safe_load`; Jinja2 (autoescape); stdlib `sqlite3`, `subprocess`, `hashlib`; pytest | Fixed by MDP p.3; validated on 3.12–3.14 in Phase 0 |
| ADR-02 | Docker and Compose driven through the CLI as argv subprocesses (`docker`, `docker compose`), honouring `DOCKER_HOST`/context. No Docker SDK | One fewer dependency; works unchanged for rootless and rootful |
| ADR-03 | Operation registry: decorator registers `name → (handler, ParamsModel, side_effect: read_only|workspace|lab|vm)`. YAML references names only; unknown names rejected at validation | MDP p.13, p.18 |
| ADR-04 | Owned workspace: `$XDG_STATE_HOME/linuxforge/work/<run-id>/` (default `~/.local/state/linuxforge`), mode 0700. Every path resolved with `realpath` and required to stay inside it; no following symlinks on write (`O_NOFOLLOW`); deletion only of paths recorded in the run's ownership ledger | Path traversal / symlink-escape tests (NEG-03/04) |
| ADR-05 | Safe executor: `subprocess.run(argv: list[str], shell=False)`, minimal env, `timeout` from monotonic deadline, stdout/stderr capped (default 256 KiB, truncation recorded), process group killed on timeout | CORE-007/008, SAFE-02 |
| ADR-06 | Docker lab = Compose project `linuxforge`; every resource labelled `io.linuxforge.owned=true`, `io.linuxforge.run=<id>`; `cap_drop: [ALL]` + minimal adds; `mem_limit`, `cpus`, `pids_limit` mandatory; `read_only: true` where feasible; published ports bound to `127.0.0.1` only; legacy services on an `internal: true` network | SAFE-03/05/06 |
| ADR-07 | Lab subnet chosen at `lab up` from a candidate list (default `10.213.7.0/24`) after checking host routes and Docker networks for collisions | MDP p.6 "collision-checked subnet" |
| ADR-08 | Run ID `YYYYMMDDTHHMMSSZ-<8 hex>`; UTC timestamps (ISO 8601); durations from `time.monotonic_ns()` | EVD-001/002, BM-05 |
| ADR-09 | Evidence bundle exactly as MDP p.10 (`manifest.json`, `environment.json`, `experiment.yaml`, `result.json`, `stdout.log`, `stderr.log`, `assertions.json`, `metrics.csv`, `recovery.json`, `cleanup.json`, `report.html`, `SHA256SUMS`); files not applicable are written as explicit "not applicable" records, never omitted silently; `verify-evidence` recomputes every hash | EVD-001…015 |
| ADR-10 | CLI exit codes: `0` success/PASS, `1` FAIL, `2` usage or schema error, `3` ERROR, `4` TIMEOUT, `5` BLOCKED, `6` SKIP-only, `130` interrupted | CLI-19 |
| ADR-11 | History: SQLite at `$XDG_STATE_HOME/linuxforge/history.sqlite3`, one row per run (id, experiment, status, timings, evidence path, commit) | CORE-015 |
| ADR-12 | Redaction filter applied when evidence is written for publication: hostname, username, home path, host IPv4s, MAC/link-local IPv6, configured secrets | SAFE-09 |

## 5. Experiment definition (MDP p.13, refined)
```yaml
id: EXP-009
name: File permission verification
backend: native            # native | docker | vm
requires: [linux]
timeout_seconds: 15
setup:     [{op: create_owned_file, path: perm_test.txt}]
execute:   [{op: set_file_mode, path: perm_test.txt, mode: "0640"}]
assertions:
  - {type: file_mode, path: perm_test.txt, expected: "0640"}
cleanup:   [{op: remove_owned_file, path: perm_test.txt}]
syllabus:  [LAB02-07]          # trace IDs from SYLLABUS_TRACEABILITY_MATRIX.csv (LAB02 g: permissions)
requirements: [FS-007]
```
Paths are workspace-relative only. The MDP example's bare operation names (`create_owned_test_file`) become `op` +
typed parameters (AR-2). Backend `native` is used here because EXP-009 is class A.

## 6. Proposed plan changes (need approval; not applied)
| PCR | Change | Evidence | Effect |
|---|---|---|---|
| PCR-01 | Allow EXP-027/031/032/055 to run as class A inside an unprivileged user+net namespace (`unshare -rn`), in addition to the VM | Unprivileged user+net namespace verified working (environment probe) | More VM-free verified experiments; no host network change |
| PCR-02 | Allow EXP-030 (DHCP) in Docker on an `internal: true` network with no external route | Docker installed | DHCP verifiable without VM; isolation must be proven by test |
| PCR-03 | Allow EXP-014 (umask) as class A | umask is per-process | Simplification only |
| PCR-04 | Rootless Docker as the default Docker backend | User systemd manager active with cgroup delegation (2026-12-08) | Removes root-equivalent group requirement |

## 7. Repository layout (MDP p.14, unchanged)
`src/linuxforge/{cli.py,__main__.py,core/,backends/,system/,filesystem/,networking/,services/,security/,automation/,faults/,recovery/,benchmarking/,reporting/}`,
`experiments/{opensource,system,filesystem,network,services,bash,security,virtualization}/`, `fault_scenarios/`,
`laboratories/{docker,lamp,fedora,storage,kubernetes}/` (`fedora/` holds the Rocky/Fedora VM guide),
`scripts/{bash_lab,installation,automation,cleanup}/`, `benchmarks/`, `dashboard/`,
`tests/{unit,integration,security,recovery,regression}/`, `evidence/sample_verified_run/`, `docs/…`, `examples/`,
`.github/workflows/`, `pyproject.toml`, `requirements.lock`, `compose.yaml`, `Makefile`. Directories are created only when their first real file is written (no empty scaffolding).

Implementation note (Day 1): adapter-layer handlers are grouped by domain as `src/linuxforge/operations/<domain>.py` (e.g. `system.py`, `workspace.py`) and the evidence engine is the `src/linuxforge/evidence/` package; `safety/guards.py` holds host-protection checks. This is a module-naming refinement of the layer→package table in §2, not a change of layers or responsibilities.
