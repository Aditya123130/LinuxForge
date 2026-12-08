# LinuxForge 1.0 — Day 2 Execution Plan (G2)

**Not started.** Day 2 begins only after the owner accepts G1 (`DAY_01_FINAL_REPORT.md`) and Codex has reviewed
the `day1/core` branch. The branch is then merged into `main` locally with `--no-ff`. Work happens on `day2/system`.
Scope is from `MASTER_EXECUTION_PLAN.md` (Day 2 row); nothing here changes the plan.

## Preconditions
| # | Precondition | State at end of Day 1 |
|---|---|---|
| P1 | G1 accepted by owner | Pending (engineering G1 PASS) |
| P2 | Codex review of Day 1 (architecture, security, regression) with findings resolved or accepted | Pending |
| P3 | `requirements.lock` validated on CPython 3.12 and 3.13 (R-28) | Open: only 3.14.4 validated for the Day 1 lock |
| P4 | Rootless Docker reachable (`linuxforge doctor`) | Yes at end of Day 1 (re-check, R-25) |

## Work packages (in order; minimal default path first)
| # | Task | Output | Requirements | Done when |
|---|---|---|---|---|
| 1 | Merge `day1/core` → `main` (`--no-ff`) after P1/P2; branch `day2/system` | clean history | PROC-* | `make check` green on `main` |
| 2 | Run history (SQLite, `$XDG_STATE_HOME`) and suites (`run --suite`, `run --all`) | `core/history.py`, CLI | CORE-015, CORE-016, CLI-08, CLI-09 | tests incl. interrupted-run and concurrency cases |
| 3 | Storage guard as a typed parameter type (devices and `/mnt/<drive>` rejected at schema time) | `safety/` + tests | NEG-06 | G2 check: a definition naming `/dev/sd*`, `/dev/nvme*` or `/mnt/c` is rejected by a test |
| 4 | Class A system experiments as registered read-only operations: EXP-004 environment, 005 directory structure, 015–020 process/memory/devices/disk usage, 058 file integrity, 059 health report, 060 evidence round-trip | YAML + handlers + tests | SYS-*, EXP-004/005/015–020/058–060 | each PASS natively with verified evidence |
| 5 | Class A file experiments in the owned workspace: EXP-006 lifecycle, 007 links, 008 search, 010 ownership (own groups only) | YAML + workspace ops | FS-001…011 | PASS + evidence; symlink/hard-link semantics asserted, workspace removed |
| 6 | Class B experiments in rootless Docker (first Docker experiments): EXP-011 users/groups, 012 locking, 013 ACLs, 014 umask, 003 package inventory | Docker operations (typed, labelled, `--network none`) | SEC-001/002, FS-* | PASS in containers; cleanup verified by label; no host accounts touched |
| 7 | Bash scripts SCR-01…12, 18, 19, 23 (+ others if time) under `scripts/bash_lab/` | ≥15 scripts + bats-free shell tests | SCR-* | `bash -n` + ShellCheck + tests pass for ≥15 scripts |
| 8 | VM storage guide draft (no destructive action): procedure for EXP-021…026 on the Rocky VM data disks | `docs/experiments/vm_storage.md` | EXP-021…026 (draft) | reviewed; execution waits for the safety gate + owner authorization |
| 9 | G2 verification script + gate report; matrix statuses via generator; tracker | records | GATE-G2 | all G2 checks hold |

## G2 checks (from `ACCEPTANCE_CRITERIA.md`)
All class A/B system and Bash experiments in scope PASS; ≥15 scripts pass `bash -n` + ShellCheck + tests;
physical-device storage targets rejected (test); history and suites work.

## Not on Day 2
Lab services and `lab up/down` (Day 3), fault/recovery engines (Day 4), any partitioning/LVM/RAID/LUKS execution
in the VM (needs the safety gate and owner authorization), HTML report (Day 5), push/publication (not approved).

## Time boxes (≈9 h)
Tasks 1–3: 1.5 h · 4: 2 h · 5: 1.5 h · 6: 2 h · 7: 1.5 h · 8–9: 0.5 h.
If behind at the 6 h mark: keep task 3 (safety) and the G2 script count; defer EXP-003/012 and SCR beyond 15.
