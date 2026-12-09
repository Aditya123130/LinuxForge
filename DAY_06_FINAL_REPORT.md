# LinuxForge 1.0: Day 6 final report (gate G6)

- **Date:** 2026-12-09.
- **Branch:** `day6/qualification`, from `main` at `5821702` (the integrated hardening head).
- **Gate commit:** `6fcbc94`.
- **Record:** `docs/day6/g6_verification_2026-12-09_r2.txt`. The first run, which FAILED, is kept as `docs/day6/g6_verification_2026-12-09.txt`.
- **Review:** internal self-review by Claude Code, the sole engineering agent (owner decision A10). No independent review took place.

## 1. Executive summary

**G6: PASS** (engineering evaluation). The gate condition (`ACCEPTANCE_CRITERIA.md`) is met:
- 0 open Critical or High defects;
- ≥70 meaningful tests passing (1102 passed);
- the clean installation re-run;
- the CI workflow passing locally (`make ci`).

The CI workflow has **not** run on GitHub, because push is not approved (A9).

The first G6 run failed one check, and the failure was real. It was a defect in the qualification script, not in the package (D6-DEF-002). It was fixed and the gate re-run; both records are kept.

## 2. Work packages (MASTER_EXECUTION_PLAN §2, Day 6)

| Work | Result |
|---|---|
| Integration, negative, security and regression tests | Done during the Days 1-5 hardening audit (`DAYS_01_TO_05_COMPREHENSIVE_AUDIT.md`): 1102 tests. 112 are regression-marked: every defect regression test carries the marker. |
| Clean installation | Wheel and sdist built. The wheel, installed with the pinned set on CPython 3.12.16, 3.13.18 and 3.14.4: 1065 non-Docker tests pass against the installed package, and EXP-001/002/009 run and are verified outside the checkout. The sdist installs, runs EXP-002 and verifies it. |
| CI workflow | New `make ci` target runs the steps of `.github/workflows/ci.yml` locally: lint, mypy, ShellCheck, matrices, tests without Docker or VM, clean install, whitespace. Result: PASS, 1065 passed, 37 Docker tests deselected. Logs kept in `docs/day6/ci_local_2026-12-09*.txt`. |
| Defect fixing | D6-DEF-001 and D6-DEF-002 (§4). |
| `SECURITY.md`, `LIMITATIONS.md`, `CHANGELOG.md` | Written; included in the sdist. |
| README | Rewritten (D6-DEF-001): verified status, supported platform, prerequisites, quick start, developer checks, documents. |
| G6 verification script | `scripts/g6_verify.sh`, 9 checks. |

## 3. Test totals (TST-08; record `docs/day6/g6_verification_2026-12-09_r2.txt`)

| Run | Collected | Executed | Passed | Failed | Errors | Skipped | Deselected |
|---|---|---|---|---|---|---|---|
| `make check` (full, rootless Docker up; JUnit) | 1102 | 1102 | 1102 | 0 | 0 | 0 | 0 |
| `make ci` (CI steps, no Docker, no VM) | 1102 | 1065 | 1065 | 0 | 0 | 0 | 37 (Docker): **not counted as passed** |
| Installed wheel on CPython 3.12.16 / 3.13.18 / 3.14.4 (each) | 1102 | 1065 | 1065 | 0 | 0 | 0 | 37 (Docker) |

**Collected per marker** (markers overlap):

| Marker | Count |
|---|---|
| unit | 414 |
| integration | 255 |
| security | 438 |
| regression | 112 |
| cli | 49 |
| recovery | 31 |
| docker | 37 |
| vm | **0** |

VM-marked tests are reported on their own line (TST-12). None exist in 1.0. The Rocky VM is boot-qualified separately (`docs/day1/rocky_vm_qualification_2026-12-08.txt`).

**Coverage:** line 95.90% and branch 90.07% with Docker (`COVERAGE_IMPROVEMENT_REPORT.md`). On the CI path without Docker, `make ci` reports 87% combined.

## 4. Defects (internal review pass and honest results)

| ID | Severity | Found by | Defect | Fix |
|---|---|---|---|---|
| D6-DEF-001 | Low | Day 6 review | `README.md` had not changed since Phase 0 and said "No code exists yet". | Rewritten (`d878aa8`). The quick start is re-run from a fresh clone at Day 7 (A16). |
| D6-DEF-002 | Low | G6 run 1 (FAIL) | `scripts/python_compat.sh`, written on Day 1, copies `tests/` out of the checkout but not the Day 3 `laboratories/` files that `tests/security/test_lab_compose.py` reads. Against the installed package that gave 9 failed and 9 errors on all three Pythons, and the 27 ShellCheck cases skipped. | Copies `laboratories/` and links the project ShellCheck (`fcf2e8e`). Run 2: 1065 passed, 0 skipped. |

Both defects are in `DEFECT_CLOSURE_MATRIX.csv`, which holds 51 defects in all, every one CLOSED:

| Severity | Count |
|---|---|
| High | 4 |
| Medium | 16 |
| Low-Medium | 2 |
| Low | 29 |
| Critical | 0 |

**Process notes:**
- The CI log of run 1 was written as `.log`, which `.gitignore` excludes. It was renamed to `.txt` so it could be tracked. Its G6 record still names the old path.
- The review found no safety defect in the Day 6 changes. They are documents, a Makefile target and two scripts; no package code changed on Day 6.

## 5. Requirements (generator, `--check` OK)

| Status | Count |
|---|---|
| VERIFIED | 244 (239 after the audit) |
| DONE | 16 |
| IN_PROGRESS | 14 |
| DOCUMENTED | 9 |
| DEMONSTRATED | 1 |
| IMPLEMENTED | 4 |
| BLOCKED | 6 |
| NOT_STARTED | 115 |

Day 6 changes:
- **VERIFIED:** TST-08, 12, 13 and 14; PKG-03 and PKG-06.
- **DONE:** PKG-05, PKG-07, SAFE-10, GATE-G6.
- **Still open:** PKG-10 is IN_PROGRESS until `RELEASE_NOTES.md` exists (Day 7). TST-11 stays IMPLEMENTED, because the workflow has never run on GitHub.

Syllabus trace (unchanged on Day 6): 62 VERIFIED, 10 IN_PROGRESS, 33 DOCUMENTED, 2 DEMONSTRATED, 83 NOT_STARTED.

## 6. Not done, and why

- **Hosted CI** (TST-11, A15): never run, because push is not approved. The evidence offered is the local run of the same steps. It does not show the hosted result.
- **Independent review** (A18): outstanding for owner disposition (`POST_AUDIT_GATES.md` §5).
- **Supply chain**, open for owner disposition:
  - H-01: actions pinned by tag, not SHA;
  - H-02: lock without hashes;
  - H-03: no vulnerability scan.

## 7. Decision and handover

- **G6: PASS** on `6fcbc94` (internal self-review).
- **Integration:** fast-forward `main` to the Day 6 head, then Day 7 on `day7/release`.
- **Day 7 deliverables:**
  - A01-A20 evaluated with evidence;
  - README completion (REL-01) and the A16 quick-start re-run from a fresh clone;
  - demo rehearsal (REL-14/16, A20);
  - academic report (A19, REL-12) and the 14-slide presentation (REL-13);
  - `RELEASE_NOTES.md`, SBOM if feasible, release checksums and representative redacted evidence;
  - final defect register and limitations;
  - GO / CONDITIONAL GO / NO-GO recommendation.
- **Stop point:** the owner's release approval. No push, tag or publication.
