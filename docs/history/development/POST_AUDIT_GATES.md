# LinuxForge 1.0: post-audit gate requalification (G1-G5)

- **Date:** 2026-12-09.
- **Branch:** `hardening/days1-5`.
- **Commit requalified:** `db79a8d`.
- **Records:** dated new files in `docs/hardening/g{1..5}_requalification_2026-12-09.txt`.

The original gate records in `docs/day1..day5/` are unchanged. All reviews named here are internal self-review passes by Claude Code, the sole engineering agent (owner decision A10), and none was independent (see §5).

## 1. Why requalify

The Days 1-5 retrospective audit (`docs/history/development/DAYS_01_TO_05_COMPREHENSIVE_AUDIT.md`) changed code that every earlier gate depends on:
- the executor, the workspace, evidence writing and verification;
- the CLI output path;
- the lab images;
- the parameter models of every operation.

It closed 28 defects (HRD-001..028), recorded in `DEFECT_CLOSURE_MATRIX.csv`. A gate passed on an earlier commit says nothing about `db79a8d`, so every gate was re-run on that commit with its own script.

## 2. Method

- **Scripts.** The five gate scripts ran one after another, from 00:43 to 01:09 UTC on 2026-12-09:
  - `scripts/g2..g5_verify.sh` existed already.
  - `scripts/g1_verify.sh` is new (`db79a8d`). It scripts the command list in `docs/history/development/DAY_01_EXECUTION_PLAN.md` ("G1 verification script"), which was executed by hand on Day 1.
- **Tree state.** The tree was clean at `db79a8d` when the chain started (`git status --porcelain` empty). G2-G5 print `dirty: yes` and G1 prints "1 modified path(s)". The only changed paths were the requalification records themselves, which were being written into `docs/hardening/` (untracked until `ab2bd65`). Nothing else in the repository was edited during the chain.
- **Environment:** WSL2 Ubuntu 26.04, CPython 3.14.4 (`.venv`), rootless Docker 29.1.3 (`rootless` context only). The default lab was brought up and down by the scripts themselves.
- **Durable evidence.** The run bundles are in `./evidence/`, which is git-ignored and local. The G1 bundles are written to a temporary directory and removed by design, as on Day 1.
- **Redaction.** The records are redacted (`<home>`, `<user>`, `<host>`, `<tmp>`). They were checked afterwards: they contain no host name, user name or home path. The only IP addresses are the lab's own subnets (10.213.7.0/24, 10.213.8.0/24) and 127.0.0.1.

## 3. Results

| Gate | Checks | Result | Key observations (from the record) |
|---|---|---|---|
| G1 | 13/13 PASS | **PASS** | Fresh-venv editable install; `--version` 1.0.0.dev1. Catalogue: 36 implemented, 24 planned. Dry run wrote 0 bundles. EXP-001 / 002 / 009 PASS, cleanup verified, each bundle verified (11 files). `doctor`: 65 available / 3 unavailable / 1 limited. **1102 passed**, 1 warning. |
| G2 | 10/10 PASS | **PASS** | `make check` 1102 passed. 27 Bash lab scripts (25 SCR-numbered), 0 syntax/ShellCheck problems. 139 script tests and 51 storage-guard tests pass. Suite `day2` run `20261209T005141Z-0b07879d`: 26/26 PASS, including EXP-019 with the new host interface and host-name checks (`20261209T005205Z-1cad8885`). 26 bundles verified, no container residue. The wheel runs a packaged script. |
| G3 | 19/19 PASS | **PASS** | Lab up and down twice from a clean state; ports on 127.0.0.1 only; backend network internal. Suite `day3` `20261209T005822Z-147a75cd`: EXP-028 / 029 / 033 / 034 / 035 PASS. EXP-033 includes the SEC-017 unauthorized-key negative control. 5 bundles verified; 0 bundles leak a key, certificate, password, host name or user name. From the wheel: lab up, EXP-034, lab down. No residue. |
| G4 | 12/12 PASS | **PASS** | 52 recovery and fault tests. Suite `day4` `20261209T010409Z-0951cdf1`: FLT-07 / 06 / 02 / 10 / 01 PASS, each detected and recovered on attempt 1, cleanup verified, all four timings present. EXP-034 PASS after FLT-01. `lab down` verified. The class A fault suite was repeated twice, both PASS. No residue. |
| G5 | 16/16 PASS | **PASS** | 25 report-escaping and benchmark-method tests. 7 tracked campaigns intact and qualifying. Re-runs on this commit, each qualifying (3 warm-ups + 30, 0 failed): BENCH-01 `20261209T010836Z-8c9c008e`, BENCH-03 `20261209T010839Z-9394848f`, BENCH-06 `20261209T010845Z-331ece11`. Suite `virtualization` `20261209T010851Z-00be21d4`: EXP-053 16/16, EXP-054 10/10, both verified. `report.html`: 0 script tags, CSP present. `coverage`: 36/36 experiments and 5/5 faults verified here. The wheel runs, reports and benchmarks. 0 containers left. |

Every gate ran `make check` (ruff, mypy --strict, ShellCheck, matrices `--check`, full pytest including Docker), and every run passed 1102/1102.

## 4. Decision

- **G1-G5: PASS on `db79a8d`, post-audit.** This is an engineering evaluation by internal self-review.
- **The G5 decision is final:** the G5 gate checks passed before the audit (`948811c`) and again after it (`db79a8d`).
- **Feature freeze finalized,** with the scope recorded in `PROGRESS_TRACKER.md`. During the audit, under the owner's hardening instruction and before the freeze was finalized, the following gap closures were added to existing experiments and to `doctor`; no experiment, fault or benchmark was added:
  - CORE-004 package discovery;
  - the SEC-017 negative control in EXP-033;
  - host interface, address and host-name inspection in EXP-019 (NET-001 / 002 / 007).

## 5. A18: separate review, and whether it was independent

- **Criterion.** `ACCEPTANCE_CRITERIA.md` A18 says "Separate review pass", with "Codex review reports for G3/G6/G7 with dispositions" as its verification method.
- **Owner decision A10 (2026-12-08).** Codex review was withdrawn. Claude Code is the sole agent and performs separate internal review passes, never described as independent. `PROGRESS_TRACKER.md` records that A18 would be met that way.
- **What was done.** Separate internal review passes at G1-G5, and this retrospective audit (stages A-E, security campaigns A-H). The same agent wrote and reviewed the code, so **no review was independent**.
- **Status.** The "separate pass" wording is met under A10. Genuinely independent review is **OUTSTANDING**. The hardening instruction requires that this not be silently declared satisfied, so the condition is carried to the release decision (G7) for **owner disposition**. The options are:
  - accept A18 as met by internal passes under A10, as a declared limitation; or
  - arrange an independent reviewer before release.

## 6. Not requalified, and why

- **Hosted CI** (TST-11, A15): never run, because push is not approved (A9).
- **Class C items** (SELinux, firewalld, storage, IP configuration, VM networking): not part of G1-G5. The destructive storage experiments EXP-021..026 remain BLOCKED pending owner authorization.
- **The 26 hardening re-run bundles** (`docs/hardening/reruns_2026-12-08.txt`): they were lost in the WSL restart of 2026-12-09 00:18. They are not gate evidence; this requalification replaces them.
