# LinuxForge 1.0.0: final engineering report

- **Date:** 2026-12-09.
- **Branch:** `day7/release`.
- **Engineering agent:** Claude Code, the sole engineering agent (owner decision A10). Codex was not involved.
- **Nature of the reviews:** every review in this campaign was an internal self-review.
- **Not done:** no push, no tag, no publication.

## 1. Source identity

| | |
|---|---|
| Version | `1.0.0`, promoted locally from `1.0.0rc1` in `73f0014` |
| Final qualified source | `a4366b7`, after the LF-REV-001..004 corrections. G7 r3 ran on a clean tree here. `502a959` (G7 r2) was the first final source; it is superseded |
| Review archive commit | See `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` and `docs/release/final/review_archive_manifest.txt`. It differs from `a4366b7` only by documents and records script `scripts/review_archive.sh` (see `git diff --stat 502a959 <archive commit>`) |
| Historical candidate records | Kept unchanged: `docs/history/day7/` (G7 r1-r3 on rc1), `docs/history/frontend/`, `docs/release/final/a16_reconciliation_2026-12-09.txt` |

## 2. What this campaign did

| Step | Result |
|---|---|
| Git state | Verified at the start (`34aa28d` = `main`). Files reported as changed on disk during the campaign were compared with `HEAD`; nothing unexpected was found, and nothing was reset or discarded |
| G7 inspection and A16 reconciliation | A16 had been a false CONDITION: the gate looked for one fixed record path. Fixed in `37d75da`; reconciliation record in `docs/release/final/` |
| Frontend | Frozen. No redesign. One defect fixed (FIN-DEF-003). Browser tests pass at 4 widths; new 1.0.0 screenshots taken |
| Focused source and security review | Core engine, filesystem, Docker, LAMP, fault/recovery, evidence, frontend. 3 defects found, fixed and regression-tested |
| A11 and A18 packages | `docs/release/human_review/` (12 files). No conclusion pre-filled |
| Promotion to 1.0.0 | Rebuilt twice, byte-identical. Python 3.12, 3.13 and 3.14 qualified. Fresh-clone quick start passed. G7 requalified |
| Review archive | Built from git, so only tracked files are included. Verified file by file against the commit, rebuilt twice for byte identity, and scanned for keys and identity |

## 3. Defects found in this campaign

| ID | Severity | Summary | Fix | Regression |
|---|---|---|---|---|
| FIN-DEF-001 | Medium | The release evidence logs were git-ignored, so a fresh clone or archive could not verify the representative bundles | `36bee53` | `tests/regression/test_tracked_evidence_complete.py` |
| FIN-DEF-002 | Medium | A definition with only optional assertions could report PASS while its only check failed | `086ce87` | `tests/regression/test_status_needs_a_mandatory_check.py` |
| FIN-DEF-003 | Low | The overview page printed an evidence root outside the home directory verbatim, so a user or host name could appear | `2339fed` | `tests/regression/test_overview_root_redacted.py` |

**Totals at the end of the final campaign.** 56 defects recorded over the project, all CLOSED; 0 Critical; 4 High, all closed earlier. After §3a there are 60. Details in `docs/release/qualification/FINAL_DEFECT_STATUS.md`.

**Areas checked with no new defect:**
- cleanup versus the persistent lab;
- rootless-only enforcement;
- 12 LAMP negative probes;
- the TLS floor;
- secret handling;
- per-file redaction of evidence;
- recovery status paths.

## 3a. Remediation of the separate AI-assisted review (LF-REV-001..004)

The owner supplied an AI-assisted review of the 1.0.0 archive (`ce6235a`). It reported four findings. Each was reproduced and its severity assessed (all four proposed severities were agreed). Each was corrected minimally and regression-tested. Before and after evidence is in `docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md`.

| ID | Severity | Summary | Fix | Regression |
|---|---|---|---|---|
| LF-REV-001 | High | The blocking stdin write bypassed the timeout when a child did not read | `15e9c6b` | `tests/regression/test_executor_stdin_deadline.py` (7) |
| LF-REV-002 | High | `not_equals` and `not_contains` passed on incompatible types | `d1b077e` | `tests/regression/test_negative_checks_type_mismatch.py` (26) |
| LF-REV-003 | Medium | The workspace rename was check-then-act | `0228443` | `tests/regression/test_workspace_rename_noreplace.py` (9) |
| LF-REV-004 | Low | The review kit referenced records outside the archive | `e6ca7e5` | ZIP-only verification; handover kit |

**Totals now:** 60 defects, all CLOSED; 0 Critical; 6 High.

This review does not satisfy A11 or A18. Both stay CONDITION.

## 4. Results on the final source

| | |
|---|---|
| Tests | `make check` 1,196 / 1,196 passed, 0 failed, 0 skipped (G7 r3, `a4366b7`). This includes 37 Docker tests and 26 Chromium browser tests with axe-core |
| Coverage | Line 95.80% (5,953/6,214); branch 90.45% (1,610/1,780). Recovery, evidence verification and the safety guards are at 100%/100% (`docs/release/qualification/FINAL_COVERAGE_SUMMARY.md`) |
| Python | CPython 3.12.16, 3.13.18 and 3.14.4: wheel installed with the lock; 1,138 passed and 21 structural skips on each; EXP-001/002/009 passed and verified |
| Functional | 36/36 experiments PASS (36 of 60 implemented); 27 Bash lab scripts (139 script tests); 5/5 faults PASS with REC fields; EXP-054 10/10; lab up/down ×2; 7 benchmark campaigns verified; 13 evidence bundles and campaigns verify; tamper rejected; 0 residue; 12/12 LAMP negative probes re-run as expected |
| Quick start | 12/12 README commands exit 0 on a fresh clone of `9e6ebd5` |
| G7 | **16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL**. See `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv` |

Full counts are in `docs/release/qualification/FINAL_TEST_SUMMARY.md`.

## 5. Recommendation

**CONDITIONAL GO** (`docs/release/qualification/RELEASE_ACCEPTANCE.md` §7). Every engineering criterion that engineering can satisfy is PASS. The remaining items are not engineering work:

1. **A11 and A18.** An independent human security review and code review of the exact source. Engineering must not perform or pre-fill these.
2. **A19.** The student completes the academic report.
3. **A20.** The presenter performs and records the narrated demo rehearsal.
4. **Owner authorization.** Separate authorization for any tag, push or publication.

Limitations are listed in `docs/release/qualification/FINAL_KNOWN_LIMITATIONS.md`.
