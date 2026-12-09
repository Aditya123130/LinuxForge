# LinuxForge 1.0: Days 1-5 comprehensive retrospective audit

- Period: 2026-12-08 to 2026-12-09.
- Branch: `hardening/days1-5`, created from `a864e59` (the G5 pre-audit record).
- Reviewer: Claude Code, the sole engineering agent.

**Internal self-review only.** No independent or external review took place.

Companion documents:
- `SECURITY_ADVERSARIAL_TEST_REPORT.md`: campaigns A-H, findings in full;
- `COVERAGE_IMPROVEMENT_REPORT.md`: line and branch coverage, measured;
- `DEFECT_CLOSURE_MATRIX.csv`: all 49 defects, Days 1-5 and the hardening audit;
- `REQUIREMENTS_GAP_CLOSURE.md`: gaps closed and gaps remaining;
- `POST_AUDIT_GATES.md`: the G1-G5 requalification.

## 1. Starting point (verified before the audit)

- Gates G1-G4 PASS and were integrated into `main` (`7f59d2f`).
- G5 gate checks PASS on `948811c` (`docs/day5/g5_verification_2026-12-08.txt`), recorded as pre-audit with the freeze provisional.
- The working tree was clean on `a864e59`.
- Baseline coverage, measured on `a864e59`:
  - lines 5048/5638 = 89.54%;
  - branches 1236/1588 = 77.83%.
  - The baseline run overlapped edits to three files (`capabilities.py`, `lab_services.py`, `inspect.py`), so their per-file baseline is approximate. The totals are as measured.
  - A clean re-measurement of `a864e59` in a temporary worktree (2026-12-09) gives lines 5084/5613 = 90.58% and branches 1260/1584 = 79.55% (`COVERAGE_IMPROVEMENT_REPORT.md` §2).
- Matrices on `a864e59`: 230 VERIFIED, 20 IN_PROGRESS, 6 IMPLEMENTED, 11 DONE, 9 DOCUMENTED, 1 DEMONSTRATED, 6 BLOCKED, 126 NOT_STARTED (409 requirements).

## 2. Consolidated gap inventory (Days 1-5 scope)

The 126 NOT_STARTED requirements break down as follows:
- 44 are Day 7 deliverables (report, slides, release);
- 9 are Day 6 (TST-08, TST-12..14, docs and packaging);
- 11 span Days 1-7.

The remainder are the gaps planned for Days 1-5:

| Group | Items | Class | Disposition in this audit |
|---|---|---|---|
| Minimum-priority gaps, host-safe | CORE-004 package discovery; SEC-017 SSH keys; NET-001/002 interfaces and addressing; NET-007 host names; SAFE-09 (HTML escaping verified on Day 5) | A/B | **Closed**: implemented, tested, run (see `REQUIREMENTS_GAP_CLOSURE.md`) |
| Minimum-priority, partly outside safe scope | SEC-004 su/sudo (su to root needs a TTY password prompt; sudo is not configured in the lab and never used on the host) | B | Carried; guided item, not counted as verified |
| Minimum-priority, vacuous until services exist | SVC-11, SAFE-06 (legacy protocol exposure rules) | B | Carried: no legacy service exists to expose; EXP-037..042 not implemented |
| Storage | FS-012..019, EXP-021..026 | C | BLOCKED: destructive storage needs owner authorization (disposable VM only) |
| VM networking, security, cloud | NET-003..005, 011, 012, 015; EXP-027, 030..032, 036, 049..052, 055..057; SEC-006..016, 020; SAFE-16 | C | NOT_STARTED: needs disposable-VM sessions, outside this campaign |
| Optional class B services and faults | EXP-037..042, SVC-05..08, NET-016..018, FLT-03/04/05/08/09, BENCH-07 | B | NOT_STARTED; optional (TGT/STR priority); recorded as scope exclusions in the freeze |
| Process and test records | TST-05, TST-07 (counts re-taken at G6/G7), TST-08, TST-11..14, PKG-01 | — | Day 6 |
| Implemented but not separately verified | SAFE-04, SAFE-10, SAFE-12, SAFE-13, SAFE-15 | — | SAFE-12 now has explicit tests (BLOCKED before execution; unverified cleanup forces FAIL). The others are process rules, verified by record review at G6. |

## 3. Per-day audit

Each day was audited in five stages:
- **A, requirements re-read:** the requirements were re-read against the plan;
- **B, implementation review:** the code was reviewed;
- **C, adversarial tests:** adversarial tests were written and run;
- **D, evidence re-check:** existing bundles were verified again and the experiments re-run;
- **E, defects:** defects were fixed with regression tests.

### Day 1: core, executor, workspace, evidence, CLI

- **A, requirements re-read:** CORE-001..020, EVD-001..015, CLI-01..20 and SAFE-01..16 were re-read. Gap found: CORE-004 (package discovery) had never been implemented. It is now implemented as `doctor` package-manager / native-program checks (commit `2cfc551`).
- **B, implementation review:**
  - Process-group signalling treated EPERM as alive (HRD-001).
  - A zombie leader looked alive (HRD-002).
  - Several workspace opens could block on FIFOs (HRD-003, HRD-004).
  - Stale cleanup could not traverse 0000 directories (HRD-005).
  - Teardown could fail on read-only owned directories and mislabelled leftovers (HRD-006, HRD-007).
- **C, adversarial tests:** campaigns A and B (25 new cases).
- **D, evidence re-check:** all 138 historical local bundles and campaigns verified again after the verifier was made stricter.
- **E, defects:** HRD-001..007 fixed in `5e755f6`.

### Day 2: system, file, process operations; Bash lab scripts

- **A, requirements re-read:** SCR-01..25, the SYS/FS/PROC experiments and NET-001/002. Gap found: NET-001/002 host interface inspection was missing. It is now `inspect_network_interfaces`; addresses are counted, never recorded (`2cfc551`).
- **B, implementation review:**
  - ID patterns accepted Unicode digits (HRD-014).
  - The DNS name parameter allowed option injection (HRD-015).
  - Native Bash-lab arguments could leave the workspace (HRD-016).
  - Four scripts mishandled awkward file names (HRD-017..019).
  - One restore check could be bypassed (HRD-020).
  - The coverage review found `ws_tar_extract` broken: an invalid tar option pair made every extraction fail (HRD-028). No experiment used it.
- **C, adversarial tests:** campaign D (a 200-case registry-wide corpus), campaign E (5 script cases) and 10 archive cases (round trip; traversal, absolute, link, FIFO and over-deep members refused before extraction).
- **D, evidence re-check:** EXP-003, 004, 017, 018, 019, 020, 043..046, 048, 058, 059 re-run: 13/13 PASS (`docs/hardening/reruns_2026-12-08.txt`).
- **E, defects:** HRD-014..016 fixed in `3ca401c`; HRD-017..020 fixed in `9a8da39`; HRD-028 fixed in `d58bc01`.

### Day 3: default Compose lab, LAMP, SSH, DNS

- **A, requirements re-read:** SVC-01..11, SEC-017/018, SAFE-03/05/14. Gap found: SEC-017 had no negative control for keys. EXP-033 now proves that an unauthorized ephemeral key is refused (`2cfc551`).
- **B, implementation review (live):**
  - X-Powered-By version disclosure (HRD-021).
  - A constraint violation answered 503 (HRD-022).
  - The request body was unbounded (HRD-023).
- **C, adversarial tests:** campaign F, run against the live lab with a rebuilt web image. SQL injection, XSS, file disclosure, method abuse, TLS downgrade and trust-store bypass were all refused.
- **D, evidence re-check:** EXP-028, 029, 033, 034, 035 re-run: 5/5 PASS.
- **E, defects:** HRD-021..023 fixed in `8b34073`.

Container runtime review (`docker inspect`): no privileged containers, no host namespaces, no host bind mounts, `cap_drop: ALL`, `no-new-privileges`, and limits set.

### Day 4: recovery engine and fault scenarios

- **A, requirements re-read:** REC-001..012, FLT-01/02/06/07/10, TST-04/09/10.
- **B, implementation review:** every status path of `run_recovery` was read against the documented rules. No defect was found.
- **C, adversarial tests:** campaign G, with 9 recovery cases:
  - an injection error gives ERROR;
  - a lying probe is never healthy;
  - a data-changing restart is not recovery;
  - detection and recovery deadlines give TIMEOUT;
  - an overrunning recovery action is recorded;
  - a verify error gives ERROR;
  - repeated runs are independent.

  `core/recovery.py` reached 100% line and branch coverage.
- **D, evidence re-check:** FLT-01, 02, 06, 07, 10 re-run: 5/5 PASS, bundles verified.
- **E, defects:** none. The engine tests were committed in `d580fc5`.

### Day 5: reports, benchmarks, virtualization, case studies

- **A, requirements re-read:** EVD-011/015, BM-01..10, ADV-01..12, EXP-053/054.
- **B, implementation review:**
  - Free-text CSV cells could be evaluated as spreadsheet formulas (HRD-024).
  - CLI output parsed Rich markup in evidence-derived text: a crash and terminal escape injection (HRD-025).
  - Stricter verification exposed an incomplete synthetic bundle in EXP-060 (HRD-026).
  - The case studies cited wrong experiment IDs and overstated isolation and enforcement (HRD-027).
- **C, adversarial tests:** CSV formula corpus, a hostile bundle against `verify-evidence`, and a container-log ESC sequence.
- **D, evidence re-check:** EXP-053, 054, 060 re-run: 3/3 PASS. The tracked campaigns in `docs/day5/benchmarks/` still verify.
- **E, defects:** HRD-024..026 fixed in `a082f54`; HRD-027 fixed in `778404e`.

## 4. Totals

- Defects found by the audit: 28 (HRD-001..028).
  - None Critical; none High.
  - 8 Medium; 2 Low-Medium; 18 Low.
- 25 of the 28 are security-relevant.
- All 28 are closed, each with a regression test, or (HRD-027) a document review.
- One defect, HRD-026, was introduced by the audit itself and caught by the full suite before integration.
- Defects from Days 1-5 before the audit: 21 (D1-DEF-001..006, D2-DEF-001..004, D3-DEF-001..004, D4-DEF-001..004, D5-DEF-001..003), all closed. See `DEFECT_CLOSURE_MATRIX.csv`.
- Gap closures: CORE-004, SEC-017, NET-001, NET-002, NET-007 (`inspect_hostname` in EXP-019, `91aca5f`), SAFE-09.

## 5. Outcome

- **Coverage** on `ab2bd65` (source identical to `db79a8d`):
  - lines 5541/5778 = 95.90%;
  - branches 1470/1632 = 90.07%;
  - the 11 critical modules all at 95.9% line or above.
- **Requalification.** G1-G5 requalified PASS on `db79a8d` (70 checks; 1102/1102 tests in every `make check`). See `POST_AUDIT_GATES.md`.
- **Matrices:**
  - 239 VERIFIED (230 at G5);
  - 13 IN_PROGRESS, 5 IMPLEMENTED, 12 DONE, 9 DOCUMENTED, 1 DEMONSTRATED, 6 BLOCKED, 124 NOT_STARTED.
- **Regression tests:** 112 regression-marked cases (9 at G5).

## 6. Incident during the audit

A WSL restart at 2026-12-09 00:18 cleared the session's scratch directory. Lost were the hardening re-run bundles and a baseline coverage JSON file.
- The re-run results printed at the time are kept in `docs/hardening/reruns_2026-12-08.txt`, labelled as no longer re-verifiable.
- The baseline totals above were recorded before the loss.
- Gate evidence comes only from the post-audit requalification runs.
- `/dev/kvm` stayed `root:kvm` and the rootless Docker daemon came back in rootless mode. Nothing on the host was changed to recover.

## 7. What this audit does not establish

- It is not an independent review. MDP acceptance item A18 named an external (Codex) review; the owner removed Codex from the project (decision A10). The condition is recorded as outstanding for owner disposition, not as satisfied.
- Passing adversarial tests show that the specific attacks fail, not that no other attack exists.
- Class C work (storage, SELinux, firewalld, VM networking, Kubernetes) was not attempted. Its status is unchanged.
