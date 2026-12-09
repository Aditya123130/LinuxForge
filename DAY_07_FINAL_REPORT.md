# LinuxForge 1.0: Day 7 final report (gate G7, release decision)

- **Date:** 2026-12-09.
- **Branch:** `day7/release`, from `main` (the Day 6 head).
- **Evaluated code:** `97f8e59` (`1.0.0rc1`).
- **Records:**
  - **G7:** `docs/day7/g7_verification_2026-12-09_r2.txt`. Run 1 is kept as `docs/day7/g7_verification_2026-12-09.txt`.
  - **Acceptance evaluation and recommendation:** `RELEASE_ACCEPTANCE.md`.
- **Review:** internal self-review by Claude Code, the sole engineering agent (A10). No independent review took place.
- **Not done:** no push, tag or publication.

## 1. Executive summary

**Recommendation: CONDITIONAL GO.** G7 evaluated A01-A20 on the release candidate:

| Result | Items |
|---|---|
| **PASS** (16) | A01-A10, A12-A17 |
| **CONDITION** (4) | A11, A18 (no independent review); A19 (student completion of the report); A20 (presenter rehearsal) |
| **FAIL** | 0 |

The same run:
- passed all 1103 tests (`make check`);
- built byte-identical wheel and sdist twice;
- re-ran the whole catalogue on `1.0.0rc1`: 36/36 experiments and 5/5 faults PASS, 0 stale.

The release itself needs the owner's decision, so the project **stops here**.

## 2. Work packages (MASTER_EXECUTION_PLAN §2, Day 7)

| Package | Result |
|---|---|
| README completion (REL-01) | Architecture diagram, catalogue, benchmark chart from the real data (`scripts/benchmark_chart.py`), CI status, demo, academic context |
| ARCHITECTURE as built | Section 0 added; the Phase 0 record kept below (D7-DEF-001) |
| Demo (REL-14, REL-16) | `scripts/demo.sh`; scripted rehearsal, every step exit 0 in 36 s (`docs/day7/demo_rehearsal_2026-12-09.txt`); `docs/day7/DEMO_RUNBOOK.md`, a 7:45 narrated plan |
| README quick start (A16) | `scripts/quickstart_check.sh`: fresh clone, every README command exit 0, no residue |
| Academic report (A19, REL-12) | `docs/report/LinuxForge_Academic_Report.md`: MDP sections, real outputs, an AI-assistance declaration; student sections left as placeholders |
| U1 case study | `docs/case_studies/open_source_software.md`, DOCUMENTED. Six U1 trace rows move NOT_STARTED → DOCUMENTED |
| Presentation (REL-13) | `docs/presentation/LinuxForge_Presentation.html`: 14 MDP slides, offline, no external resources, chart from real data |
| Release package (REL-03..10) | Version `1.0.0rc1`; RELEASE_NOTES, CHANGELOG, SBOM, SHA256SUMS; 6 representative evidence bundles |
| G7 (A01-A20) | `scripts/g7_verify.sh`, PASS / FAIL / CONDITION per item |

## 3. Defects (internal review pass and honest results)

| ID | Severity | Found by | Defect | Fix |
|---|---|---|---|---|
| D7-DEF-001 | Low | Day 7 review | ARCHITECTURE.md still described the Phase 0 proposal ("nothing is implemented") | `f5e780c`: section 0, as built |
| D7-DEF-002 | Low | G7 run 1 | A refused `lab up` (lab already running) printed "torn down again", although the running lab was correctly left untouched. In the same run, the G7 script called `lab up` while A04's lab was still up and printed a misleading "lab up FAILED" line | `413d222`: the message distinguishes refusal from teardown; the script starts its own clean lab; regression tests on a fake and the real lab |

Register: 53 defects, 0 Critical, 4 High, all CLOSED (`DEFECT_CLOSURE_MATRIX.csv`).

**Process note (disclosed).** During run 2's `make check`, for about one minute, the working tree held an uncommitted, internally consistent regeneration of the matrices (`build_matrices.py --check` OK). It was then reverted. The run started on a clean tree (`dirty: no`), and `make check` passed.

## 4. Final artifacts and the quick start on the final commit

After G7, only documents changed (no file under `src/` or `tests/`). But the wheel and sdist embed README and CHANGELOG, so on commit `421e6b7` the following was redone.

**Artifacts** (`docs/release/artifacts_check_2026-12-09.txt`):
- built twice, byte-identical;
- `docs/release/SHA256SUMS` checks OK:
  - wheel `1475e42c…`;
  - sdist `913b3d96…`;
  - SBOM;
- installed with the lock into a fresh venv (CPython 3.14.4): `linuxforge 1.0.0rc1`;
- EXP-002 PASS from outside the repository, and its evidence verified.

**Quick start** (`docs/day7/quickstart_rerun_2026-12-09_r2.txt`):
- fresh clone of `421e6b7`, README sha256 `bbffdf6f…`;
- all 12 README commands exit 0;
- 0 LinuxForge containers left.

The commits after `421e6b7` add only these records and the tracker. None is part of the wheel or sdist, so the checksummed artifacts are those of the final head. This was re-checked by rebuilding there (§7).

## 5. Requirements (generator, `--check` OK)

| | Count |
|---|---|
| Requirements | 409 |
| VERIFIED | 269 |
| DONE | 30 |
| IN_PROGRESS | 19 |
| DOCUMENTED | 9 |
| IMPLEMENTED | 4 |
| BLOCKED | 6 |
| DEMONSTRATED | 1 |
| NOT_STARTED | 71 |

Day 7 layer: ACC-A01..A20, REL-01..16, MET-01..08, PKG-10, TST-07, GATE-G7. The four CONDITION items, REL-12, REL-14 and GATE-G7 stay IN_PROGRESS until the owner decides.

Syllabus (190 rows):

| Status | Rows |
|---|---|
| VERIFIED | 62 |
| IN_PROGRESS | 10 |
| DEMONSTRATED | 2 |
| DOCUMENTED | 39 |
| NOT_STARTED | 77 |

## 6. Not done, and why

- **Independent review (A18/A11):** none took place, because Codex was withdrawn (A10). Owner disposition is needed.
- **Hosted CI (A15, TST-11):** push is not approved (A9).
- **Presenter rehearsal (A20) and report completion (A19):** these are the student's tasks.
- **Screenshots and a screen recording:** none were made, because no screen-capture tool was used. The README and report use real terminal output and a chart generated from the data.
- **Report page count:** not measured, because no document renderer is installed and installing one would need approval.
- **Scope not implemented:** listed in `LIMITATIONS.md`.

## 7. Decision and handover

- `main` is fast-forwarded locally to the Day 7 head; the hash is in `PROGRESS_TRACKER.md`. **Nothing is pushed, tagged or published.**
- Owner decisions required (`RELEASE_ACCEPTANCE.md` §5):
  1. the release decision (CONDITIONAL GO);
  2. the A18/A11 disposition;
  3. separate approvals for the final version `1.0.0`, the tag, the push, and any publication.
