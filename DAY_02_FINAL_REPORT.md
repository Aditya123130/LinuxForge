# LinuxForge 1.0 — Day 2 Final Report (gate G2)

Date: 2026-12-08 · Branch: `day2/system` · Gate record: `docs/day2/g2_verification_2026-12-08.txt`.

All review statements in this report come from a separate **internal self-review pass** by Claude Code, the sole engineering agent (owner decision A10). They are not an independent or external review.

## 1. Executive summary

**G2: PASS.** All four G2 conditions from `ACCEPTANCE_CRITERIA.md` hold. They were re-executed from a clean commit (`2a6526d`) by `scripts/g2_verify.sh`, which exited 0:

| G2 condition | Result | Proof |
|---|---|---|
| All class A/B system and Bash experiments in scope PASS | 26/26 PASS (21 native class A, 5 in the rootless lab container, class B). EXP-001/002/009 from Day 1 still PASS. | Suite run `20261208T093951Z-d62a1240`; 26/26 bundles pass `verify-evidence` |
| At least 15 scripts pass `bash -n`, ShellCheck and tests | 25 SCR scripts plus 2 helper scripts: 27 clean, 134 script tests passing | `make shellcheck`; `tests/integration/test_bash_lab_scripts.py`; `tests/docker/test_lab_session.py` |
| Physical-device storage targets are rejected (test) | Definitions naming `/dev/sd*`, `/dev/nvme*` or `/mnt/c` are rejected at load | `tests/security/test_storage_guard.py` (51 tests) |
| History and suites work | `run --suite`/`--all`; SQLite history with 26 rows for the gate suite run | `tests/unit/test_history_suites.py`, `tests/cli/test_cli.py`, the gate record |

**Not done and not claimed:**

- EXP-021…026 (partitioning, filesystems, swap, LVM, RAID, LUKS) are **BLOCKED**. They need owner authorization for destructive storage and the VM storage backend. Only the safety gate and a procedure draft (`docs/experiments/vm_storage.md`) exist.
- Nothing was pushed, tagged or published. Hosted CI has **not run**.

## 2. What was built

| Area | Files | Notes |
|---|---|---|
| History and suites | `core/history.py`, `core/suites.py`, `experiments/suites.yaml`, CLI `run --suite/--all`, `history` | SQLite with 0600 permissions, strict schema, refuses foreign, newer or corrupt databases. Suites: smoke, system, filesystem, bash, lab, day2 |
| Storage guard | `safety/storage.py`, catalogue load check | Host storage paths are rejected in any argument. Lab disks resolve only by serial `LFDATA1–3` and exactly 1 GiB, and never the root disk, a mounted disk or a partitioned disk |
| S02 system inspection | `operations/inspect.py` (11 read-only operations) | lscpu, /proc, free, ps, uptime, lsblk, printenv, FHS layout, dpkg/apt, who, journalctl, df |
| S03 filesystem | `operations/files.py` (23 workspace operations), `core/workspace.py` | Nested owned paths up to 4 levels, links, copy/move, find/grep, tar, sha256. Owner/group operations are limited to own groups; chown to root shown to fail with EPERM |
| Processes | `operations/process.py` | Owned processes by name only; no PID parameter. Each has its own process group, a start-time identity check before every signal, and is reaped in cleanup |
| Bash lab | `scripts/bash_lab/*.sh` (27), `operations/bash_lab.py` | Packaged scripts only. They run natively in a run-owned directory or streamed into the lab container |
| Lab container (class B) | `backends/docker.py` `LabSession`, `operations/container.py` (19 operations), `laboratories/docker/lab-base/Dockerfile` | Rootless context, labelled, `--network none`, `--init`, memory/pids/cpu limits, the "sysadmin" capability profile (namespaced), no mounts. Removal is verified |
| Experiments | 26 YAML definitions in `experiments/{opensource,system,filesystem,bash,security}` | 29 implemented in total |

## 3. Experiment verification (gate suite run `20261208T093951Z-d62a1240`)

| Class | Experiments | Backend | Result |
|---|---|---|---|
| A | EXP-003, 004, 005, 006, 007, 008, 010, 015, 016, 017, 018, 019, 020, 043, 044, 045, 046, 048, 058, 059, 060 | native | 21 PASS, workspace removed, evidence verified |
| B | EXP-011 (users/groups, su), 012 (locking), 013 (ACL + chown), 014 (umask), 047 (cron) | rootless lab container | 5 PASS, container removed and verified by label |
| C | EXP-021…026 | Rocky VM | **BLOCKED** (owner authorization) |

**Deviations from the plan, stated openly:**

- **EXP-048** runs natively in the owned workspace (the plan's fallback A), not in Docker.
- **EXP-003** is read-only: it queries packages but installs nothing. Installing and removing needs a networked disposable container. That is Day 3 work, and the related syllabus rows (U2-01, U2-02, U4-15) stay IN_PROGRESS.
- **EXP-011** demonstrates `su` between lab accounts: root can switch to a user, and a user without the password is refused. Becoming root through `su` needs a TTY password prompt, so SEC-004 and U4-10 stay IN_PROGRESS.
- **EXP-019** reports virtual devices only under WSL2, and records that fact.

The lab image `linuxforge/lab-base:1.0` was built locally (`make lab-image`) from the pinned digest `alpine@sha256:69447917…78bc` with apk packages acl, shadow, bash and coreutils. It has not been pushed anywhere.

## 4. Tests and quality gates (executed locally, 2026-12-08)

| Gate | Result |
|---|---|
| `make check` on the gate commit (ruff, ruff format, mypy --strict, ShellCheck + `bash -n`, matrices `--check`, pytest + branch coverage, `git diff --check`) | exit 0. **593 collected / 593 passed / 0 failed / 0 skipped**. Coverage 88% |
| Cases per marker (590 at the time of counting, one marker per case or more) | unit 276, integration 197, security 152, docker 32, cli 34, regression 9 |
| Docker tests | Run against the real rootless daemon, not skipped. No owned container remained afterwards |
| Wheel | Built in a fresh venv. It ships 27 packaged scripts and the packaged catalogue, and EXP-045 PASSes from outside the repository |
| Hosted CI | **NOT RUN** (push not authorized) |

## 5. Safety

- **No host changes.** No host account, group, crontab, package, service, firewall, network or storage change was made.
- **Class B confinement.** Class B work ran only in labelled rootless containers: no privileged mode, no host namespaces, no docker.sock, no mounts, no network.
- **No sudo** was used. The lab image build used only the rootless daemon.
- **Closed operation registry.** The registry is an explicit, closed set of 67 operations; `tests/security/test_allowlist.py` must change to add one. No operation takes a PID, a command, argv, environment or a host path. `bash` and `env` remain off the executor allowlist; packaged scripts run through `run_packaged_script` only.
- **Evidence redaction.** A scan of the 26 gate bundles found no hostname, username, home path or MAC address.

## 6. Defects (found by the internal review pass and fixed)

| ID | Severity | Defect | Fix | Regression test |
|---|---|---|---|---|
| D2-DEF-001 | High (safety) | `bash_lab_run` without `workdir` ran scripts in LinuxForge's own working directory, so `delete_lines.sh` or `cleanup.sh --apply` could change files where the CLI was started | Scripts now always run in a run-owned directory (`bash-lab-scratch` by default), and what they create is adopted and cleaned up | `tests/unit/test_day2_operations.py::test_bash_lab_run_never_uses_the_callers_working_directory` |
| D2-DEF-002 | Medium (safety) | SCR-16 accepted private 10/8 and 172.16/12 addresses on the host, which could probe machines LinuxForge does not own | Private addresses are now accepted only inside the lab container; on the host only loopback is allowed | Negative cases in `test_invalid_input_is_a_usage_error` |
| D2-DEF-003 | Low | `crond` showed as still running after `pkill`: PID 1 (`sleep`) never reaped zombies | Lab containers now run with `--init` | `test_lab_container_is_confined` asserts `Init`; EXP-047 asserts `crond_stopped=yes` |
| D2-DEF-004 | Low (test tooling) | `g2_verify.sh` used the default `history` limit (20), so it checked only 20 of 26 bundles | Uses `--limit 100`; gate re-run from a clean commit | The gate record itself |

**Other review notes (no change needed):**

- `run_packaged_script` widens the allowlist to `bash` only for the duration of one call and restores it in a `finally` block.
- Scripts that write files accept only relative paths without `..`. Workspace symlinks cannot point outside their own tree.
- `proc_wait` now catches only `subprocess.TimeoutExpired`.

## 7. Requirements status (generator; `--check` OK)

- **Requirements:** 157 VERIFIED, 11 IN_PROGRESS, 7 IMPLEMENTED, 9 DONE, 6 BLOCKED, 219 NOT_STARTED (409 total).
- **Syllabus trace:** 44 VERIFIED, 7 IN_PROGRESS, 139 NOT_STARTED (190 rows).
- **Subsystems:** S02 system inspection and S06 Bash scripts are VERIFIED. S03 is IN_PROGRESS because the class C storage items are blocked; S07 is IN_PROGRESS because of SEC-004 and the SELinux/firewalld work on Day 4.
- **CORE-004 ("Package discovery")** was not re-evaluated on Day 2 and carries over.

## 8. Release-target tracking (verified only)

| Metric | Now | MIN / TGT / STR |
|---|---|---|
| Experiments verified | 29 (EXP-001…020 except 021–026, 043–048, 058–060) | 30 / 45 / 60 |
| Bash scripts verified | 25 | 15 / 25 / 25 |
| Tests passing | 593 | 70 / 120 / 150+ |
| Backends in use | 2 (native, rootless Docker); VM qualified for boot only | 2 / 2 / 3 |

## 9. Decision and handover

**G2 PASS. Day 2 is integrated into `main` locally by fast-forward.** The hash is recorded in `PROGRESS_TRACKER.md`.

**Day 3 (`MASTER_EXECUTION_PLAN.md`, G3):**

- `lab up/down` with collision-checked isolated networks;
- DNS, SSH, Apache, LAMP and HTTPS with a local CA, plus the Experiment Registry app;
- EXP-033/034/035 must PASS, and lab ports must be bound to 127.0.0.1 only (test);
- a networked disposable container for package install/remove (EXP-003 follow-up, U4-15).

**Carried items:**

- EXP-021…026 need the owner's storage authorization;
- SEC-004 needs a guided su-to-root demonstration;
- CORE-004 needs re-evaluation.
