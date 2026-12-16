# LinuxForge 1.0 — Architecture

- **Status (2026-12-09): 1.0 as built.** Section 0 describes the implemented architecture and is authoritative.
- **Sections 1-7** are the Phase 0 review (2026-12-06), kept unchanged as the design record. Where they name packages that were never created (`reporting/`, `faults/`, `recovery/`, `backends/vm.py`, per-domain adapter folders), section 0 says what exists instead.
- **Decisions.** The ADRs were adopted except where section 0 notes otherwise. PCR-04 (rootless Docker) was approved. PCR-01/02/03 were never adopted.

## 0. As built (1.0)

| MDP layer | Package (`src/linuxforge/`) | What it does |
|---|---|---|
| 7 Interface | `cli.py` | Typer CLI with 12 commands (doctor, list, inspect, run, fault, history, verify-evidence, benchmark, coverage, report, cleanup, and lab with up/down/status) plus `--version`. Rich output through a markup-free, control-character-escaping console (HRD-025). `--json` everywhere. |
| 6 Orchestration | `core/schema.py`, `core/yamlsafe.py`, `core/catalogue.py`, `core/registry.py`, `core/capabilities.py`, `core/suites.py` | Bounded safe YAML loads into strict Pydantic models. The closed operation registry has 100 handlers, each declaring its side effect (`read_only`, `workspace`, `lab`; `vm` is defined but unused in 1.0) and its backends. Also: capability discovery (`doctor`) and the suites from `experiments/suites.yaml`. |
| 5 Engines | `core/executor.py`, `core/lifecycle.py`, `core/assertions.py`, `core/recovery.py`, `core/history.py`, `benchmarking/campaign.py`, `evidence/` (`writer.py`, `verify.py`, `report.py`, `coverage.py`, `index.py`, `provenance.py`) | The bounded argv executor (process groups, timeouts, output caps); the lifecycle state machine and status precedence; the recovery engine (REC-001..012); SQLite history; benchmark campaigns; atomic evidence bundles, verification, the HTML report and coverage. |
| 4 Adapters | `operations/` (`inspect.py`, `system.py`, `files.py`, `workspace.py`, `process.py`, `bash_lab.py`, `container.py`, `lab_services.py`, `faults.py`, `virtualization.py`) | Registered operation handlers grouped by domain, rather than one folder per domain. |
| 3 Backends | `backends/native.py`, `backends/docker.py`, `lab/` (`plan.py`, `pki.py`, `environment.py`, `clients.py`) | The native host backend with its owned workspace (`core/workspace.py`); rootless Docker run containers; the Compose lab with its collision-checked plan and local CA. **No VM backend in 1.0**: the Rocky VM is boot-qualified by `scripts/vm_rocky_qualify.sh` and used only in guides. |
| Safety | `safety/guards.py`, `safety/storage.py` | Root refusal, redaction, path and storage guards (physical devices refused). |
| Data | `experiments/` (packaged as `linuxforge/_catalog`), `scripts/bash_lab/`, `laboratories/` | 36 experiment and 5 fault definitions, 27 Bash lab scripts, and the Compose lab with its images. |

**Changes from the Phase 0 proposal:**
- About 100 operations were built, not the ~25 parametrised handlers that AR-2 estimated. Each is small and typed, and the registry stays closed.
- The evidence code lives in `evidence/`, not `core/evidence.py`.
- The fault and recovery engines are `operations/faults.py` and `core/recovery.py`.
- HTML reports are rendered by `evidence/report.py`; there is no `reporting/` package.
- Docker is accessed through the CLI as argv subprocesses (ADR-02), on the rootless context only.

## Phase 0 design record (2026-12-06, unchanged)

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
syllabus:  [LAB02-07]          # trace IDs from docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.csv (LAB02 g: permissions)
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
