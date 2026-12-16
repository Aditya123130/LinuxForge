# LinuxForge 1.0: release acceptance (G7) and release recommendation

- **Date:** 2026-12-09.
- **Candidate:** `1.0.0rc1`.
- **Branch:** `day7/release`.
- **Evaluated code:** commit `97f8e59` (sections 1-5 below, unchanged). **Requalified after the frontend redesign on commit `0ea8631`** (section 6): `docs/history/day7/g7_verification_2026-12-09_r3.txt`.
- **Records:**
  - **Gate record:** `docs/history/day7/g7_verification_2026-12-09_r2.txt`, made by `scripts/g7_verify.sh` on a clean tree.
  - **Run 1:** `docs/history/day7/g7_verification_2026-12-09.txt`. It ran on a dirty tree. It found D7-DEF-002 and is kept as recorded.
- **Reviewer:** Claude Code, in a separate internal review pass. This is **not independent review** (owner decision A10).
- **Not done:** no push, no tag, no publication.

## 1. Decision rule (MDP p.20, `docs/release/qualification/ACCEPTANCE_CRITERIA.md` §4)

| Outcome | Meaning |
|---|---|
| **GO** | A01-A18 pass |
| **CONDITIONAL GO** | Only accepted, non-critical limitations within the declared scope remain |
| **NO-GO** | An unresolved safety, functionality or reproducibility blocker remains |

`scripts/g7_verify.sh` gives each item one of three results:
- **PASS**: the stated verification method was executed and succeeded.
- **FAIL**.
- **CONDITION**: the item needs an owner decision. A CONDITION never counts as a PASS.

## 2. A01-A20

| ID | Criterion | Result | Evidence (in the G7 record unless stated) |
|---|---|---|---|
| A01 | Clean package installation | **PASS** | Wheel and sdist built twice, byte-identical. Wheel installed with `requirements.lock` into fresh venvs on CPython 3.12.16 and 3.14.4; the sdist also installed. `linuxforge --version` gives `linuxforge 1.0.0rc1`. G6 covered 3.13.18 and the full installed-package test run |
| A02 | CLI functionality | **PASS** | 49 `cli` tests over all 12 commands (the 18 CLI-01..18 forms) and their exit codes |
| A03 | Schema enforcement | **PASS** | 78 negative tests: unknown fields and operations, bad types, malformed YAML, unsafe tags, depth and size bounds |
| A04 | Reproducible default lab | **PASS** | `lab down` + `lab up` from a clean state, twice. Both times: 5 containers, database healthy, the same 3 ports, all on 127.0.0.1 |
| A05 | ≥ 30 verified experiments, ≥ 15 scripts | **PASS** | The whole catalogue was re-run on 1.0.0rc1 into a fresh evidence root: 36/36 PASS, no residue. `coverage` shows 36 verified, 0 stale. 25 numbered Bash scripts plus 2 helpers; 139 script tests pass |
| A06 | ≥ 5 fault/recovery scenarios | **PASS** | FLT-01, 02, 06, 07, 10 all PASS on 1.0.0rc1. `recovery.json` has `detected`, `recovered`, `attempts` and phase timings, with no empty REC fields (FLT-01 restoration 2.092 s) |
| A07 | Safe command execution | **PASS** | 247 executor, allowlist and hostile-parameter tests: no `shell=True`, argv only, timeouts, output caps |
| A08 | Resource limits enforced | **PASS** | EXP-054 PASS, 10/10 assertions: forks refused at `pids.max`, OOM kill (exit 137) under `memory.max` |
| A09 | Cleanup verification | **PASS** | After the full run: 0 labelled containers, networks and volumes, and 0 workspace directories |
| A10 | No unresolved critical defects | **PASS** | `docs/traceability/DEFECT_CLOSURE_MATRIX.csv`: 53 defects, 0 Critical, all CLOSED |
| A11 | No known high-severity safety defects | **CONDITION** | No High defect is open: all 4 are CLOSED with regression tests. But the criterion's method is an *independent* security review, and only internal self-review exists (A10) |
| A12 | Evidence integrity | **PASS** | All 6 release bundles and 7 benchmark campaigns verify. A tampered copy is rejected (`INVALID`) |
| A13 | ≥ 3 benchmark campaigns | **PASS** | 7 qualifying campaigns, each with 3 warm-ups, 30 measured trials, an environment record and `summary.csv` |
| A14 | Syllabus mapping, honest statuses | **PASS** | `build_matrices.py --check` OK. All 190 rows have a status. DEMONSTRATED and DOCUMENTED rows are never counted as VERIFIED |
| A15 | CI results and limitations | **PASS**, by the criterion's alternative path | Hosted GitHub Actions has **never run**, because push is not approved (A9). This is stated in README, LIMITATIONS and `ci.yml`. The same steps pass locally (`make ci`, G6) |
| A16 | README quick start verified | **PASS** | Fresh clone: every README command exits 0, no residue. Re-run on the final README: see §4 |
| A17 | Licence and dependency compliance | **PASS** | Apache-2.0 `LICENSE`. 15 runtime components (MIT, BSD, ISC, PSF-2.0); none copyleft or unknown (`docs/release/sbom.cdx.json`) |
| A18 | Separate review pass | **CONDITION** | Separate internal review passes at every gate, plus the retrospective audit, all by the agent that wrote the code. **No independent review** (`docs/history/development/POST_AUDIT_GATES.md` §5) |
| A19 | Academic report | **CONDITION** | `private academic report (outside the software repository)` has all the MDP sections and only real outputs (6,033 words). Still to do by the student: name, certificate, acknowledgements, adapting the AI-assistance declaration, and rendering to check the ~25-30 page target. Page count not measured |
| A20 | Live demo rehearsal | **CONDITION** | The scripted rehearsal passed, every step exit 0 (`docs/history/day7/demo_rehearsal_2026-12-09.txt`). A narrated 5-8 minute rehearsal by the presenter (`docs/demo-runbook.md`) has not been done |

**Totals:** 16 PASS, 4 CONDITION, 0 FAIL. Also in the same run, `make check` on `97f8e59` collected and passed 1103 tests: 0 failed, 0 errors, 0 skipped.

## 3. Recommendation: **CONDITIONAL GO**

Not **GO**, because A11 and A18 are within A01-A18 and their stated method, independent review, was not carried out.

Not **NO-GO**, because there is no unresolved safety, functionality or reproducibility blocker:
- every functional, safety and reproducibility item executed and passed on the release candidate;
- no defect is open;
- the build is reproducible.

The remaining conditions are process and academic items, all within the declared scope and all disclosed:

| # | Condition | Owner options |
|---|---|---|
| C1 | **A18 and A11: no independent review** | (a) Accept the internal passes under A10 as a declared limitation (already stated in README, LIMITATIONS, RELEASE_NOTES and the report); or (b) arrange an independent reviewer before release |
| C2 | **A15: hosted CI never ran** | Accepted by the criterion's own alternative path. A hosted run would need push approval (A9) |
| C3 | **A19: report completion** | The student completes the personal and certificate sections and renders the report |
| C4 | **A20: presenter rehearsal** | The student rehearses with `docs/demo-runbook.md` and records the timing |
| C5 | **Scope** | 24/60 experiments, 5/10 faults and BENCH-07 are not implemented. Class C labs are VM-only. Storage experiments are BLOCKED. All of this is declared in `docs/limitations.md` |

## 4. Release package (local, unpublished)

| Item | State |
|---|---|
| `dist/` wheel and sdist (`1.0.0rc1`) | Built reproducibly; local only; hashes in `docs/release/SHA256SUMS` |
| `docs/release/sbom.cdx.json` | CycloneDX 1.5, runtime dependencies |
| `docs/evidence/runs/` | 6 representative bundles, checked for identity leaks, verified |
| `docs/release/release-notes.md`, `CHANGELOG.md`, `docs/limitations.md`, `SECURITY.md` | Present |
| Academic report, 14-slide presentation, demo runbook | Present (C3, C4) |

The final artifacts and the quick-start re-run on the final README are recorded in `docs/history/development/DAY_07_FINAL_REPORT.md` §4.

## 5. Owner decisions required, nothing done without them

1. **Release decision:** CONDITIONAL GO accepted, or not.
2. **A18/A11 disposition:** C1 (a) or (b).
3. **If releasing**, separate authorizations for:
   - renaming the version to `1.0.0` (rc1 → final, then a rebuild);
   - creating the tag;
   - pushing;
   - any public release or change of visibility.

   None of these has been done.

## 6. Requalification after the frontend redesign (2026-12-09, commit `0ea8631`)

The frontend redesign changed `src/` and `tests/`: the reports, the new `coverage --html` overview, and 45 new tests. The `97f8e59` evaluation above therefore no longer qualifies the code, and G7 was re-run on the clean tree at `0ea8631`. Results: **15 PASS, 5 CONDITION, 0 FAIL.**

| Item | Result |
|---|---|
| Quality gate | `make check` 1148/1148 |
| A01-A10, A12-A15, A17 | PASS. Artifacts rebuilt byte-identically; installs on 3.12 and 3.14 and from the sdist. The full catalogue and the 5 faults were re-run: 36/36 and 5/5 PASS, 0 stale. Lab cycled twice; no residue |
| A16 | CONDITION in the run (README changed after the first quick-start record). Resolved by the re-run on `0ea8631`: 12/12 exit 0, `docs/history/day7/quickstart_rerun_2026-12-09_r3.txt` |
| A11, A18 | CONDITION, as before. **The owner's review and disposition must be made against `0ea8631`** |
| A19, A20 | CONDITION, as before (student) |

`docs/release/SHA256SUMS` now lists the `0ea8631` artifacts: wheel `b9c69ca5…`, sdist `98250682…`.

The recommendation is still **CONDITIONAL GO**, under the same owner decisions as section 5. Details are in `docs/history/frontend/FRONTEND_REPORT.md` §9. Nothing was pushed, tagged or published.

## 7. Final 1.0.0 qualification (2026-12-09, final source `502a959`)

The owner's final-completion mandate authorized promoting the version locally to `1.0.0`. It did not authorize a tag, a push or publication, and none was done.

**Changes since §6:**
- three defects found and fixed: FIN-DEF-001 (Medium), FIN-DEF-002 (Medium) and FIN-DEF-003 (Low), each with regression tests (`docs/release/qualification/FINAL_DEFECT_STATUS.md`);
- the A16 gate script fixed;
- the SBOM regenerated;
- the review packages for A11 and A18 added (`docs/release/human_review/`).

**Results.** G7 was run on the clean tree at `502a959`: **16 PASS, 4 CONDITION, 0 FAIL** (`docs/release/final/g7_verification_1.0.0_2026-12-09_r2.txt`). Per-item detail is in `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv`.

| Item | Result |
|---|---|
| Quality gate | `make check` 1154/1154; coverage line 95.82%, branch 90.32% |
| A01 | PASS. Wheel `b77e92c1…` and sdist `9b396d1e…`, byte-identical across two builds. Installs on 3.12 and 3.14 and from the sdist. The 3.12/3.13/3.14 wheel qualification on `d2e0acc` (same code) also PASS |
| A02-A10, A12-A15, A17 | PASS. Catalogue 36/36 and faults 5/5 re-run on 1.0.0; lab cycled twice; 0 residue; 56 defects, all closed |
| A16 | PASS. Fresh clone of `d2e0acc` (README `8b1a6483…`, version 1.0.0): 12/12 exit 0 |
| A11, A18 | CONDITION. No independent review exists. The package for a human reviewer is ready (`docs/release/human_review/FINAL_SECURITY_REVIEW_HANDOVER.md`, `docs/release/human_review/FINAL_CODE_REVIEW_HANDOVER.md`). **The review must be made against the exact source in `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md`** |
| A19, A20 | CONDITION (student and presenter) |

**Earlier 1.0.0 run.** The first 1.0.0 G7 run (on `d5980e6`, same counts) is kept as `docs/release/final/g7_verification_1.0.0_2026-12-09.txt`. FIN-DEF-003 superseded it.

**Recommendation: CONDITIONAL GO.** The engineering criteria are met. The release still needs:
1. an independent human security review (A11) and code review (A18), with no open Critical or High finding;
2. the student's academic report (A19) and the narrated demo rehearsal (A20);
3. the owner's separate authorizations for any tag, push or publication.

Any source change made after a review finding requires G7 requalification on the new commit.

## 8. Requalification after the AI-assisted review findings (2026-12-09, final source `a4366b7`)

The owner supplied a separate AI-assisted source review of the 1.0.0 archive (`ce6235a`). It reported four findings, LF-REV-001..004. **The review is not an independent human review and does not satisfy A11 or A18.**

**Findings.** Each was reproduced, assessed, corrected minimally and regression-tested (`docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md`):
- LF-REV-001 (High): stdin stall past the timeout; fixed in `15e9c6b`.
- LF-REV-002 (High): negative checks passed on a type mismatch; fixed in `d1b077e`.
- LF-REV-003 (Medium): non-atomic no-replace rename; fixed in `0228443`.
- LF-REV-004 (Low): the review kit referenced records outside the archive; fixed in `e6ca7e5`.

The defect register now holds 60 defects, all CLOSED.

**Results.** Fresh G7 r3 on the clean tree at `a4366b7`: **16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL** (`docs/release/final/g7_verification_1.0.0_2026-12-09_r3.txt`, `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv`).

| Item | Result |
|---|---|
| Quality gate | `make check` 1196/1196; coverage line 95.80%, branch 90.45% (`coverage_1.0.0_2026-12-09_r3.txt`) |
| A01 | PASS. Wheel `fa25afd0…` and sdist `9d9feb05…`, byte-identical across two builds. 3.12/3.13/3.14 wheel qualification on `9e6ebd5` (same code): 1,138 passed and 21 structural skips each |
| A02-A10, A12-A15, A17 | PASS. Catalogue 36/36 and faults 5/5 re-run; lab cycled twice; 0 residue; 60 defects, all closed. The 12 LAMP negative probes were re-run and behaved as expected |
| A16 | PASS. Fresh clone of `9e6ebd5`: 12/12 exit 0 |
| A11, A18 | **CONDITION.** No independent human review exists. The reviewer must examine the **new** archive named in `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md`, received in the handover kit (`REVIEWER_INSTRUCTIONS.md` §1) |
| A19, A20 | CONDITION (student and presenter) |

**Superseded.** G7 r2 (`502a959`) is kept unchanged as a record. It no longer certifies the current source.

**Recommendation: CONDITIONAL GO**, with the same conditions as §7.
