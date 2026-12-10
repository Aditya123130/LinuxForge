# LinuxForge 1.0.0: final release gate status

- **Date:** 2026-12-09.
- **Qualified implementation:** `a4366b7` (G7 r3).
- **Review archive:** `4b0f4a0`, SHA-256 `af6f5453…2467`.
- **Engineering agent:** Claude Code. No human approval is claimed anywhere in this document.

## 1. Acceptance gates (`FINAL_ACCEPTANCE_MATRIX.csv`, G7 r3; unchanged by this document)

| Gates | Result | What closes the remaining ones |
|---|---|---|
| A01-A10, A12-A17 | **PASS** (16) | — |
| A11: no known high-severity safety defects | **CONDITION** | A completed `HUMAN_REVIEW_RESULT_FORM.md` from an independent human security reviewer, with no open Critical or High finding |
| A18: separate review pass, G3/G6/G7 with dispositions | **CONDITION** | The same, from an independent human code reviewer, with a disposition for every finding |
| A19: academic report | **CONDITION** | The student completes, renders and checks the report (`PERSONAL_ACCEPTANCE_INSTRUCTIONS.md`) |
| A20: live demo rehearsal | **CONDITION** | The presenter gives a narrated 5–8 min rehearsal and keeps the record |
| **Total** | **16 PASS, 4 CONDITION, 0 FAIL** | |

**What does not count as human review.** The AI-assisted review (LF-REV-001..004) and every internal self-review are not human attestations. They do not move A11 or A18.

## 2. Identity

HEAD differs from the qualified implementation only in documents and records. A fresh clone of HEAD rebuilds a wheel and sdist byte-identical to the G7 r3 artifacts. All frozen checksums verify (`RELEASE_IDENTITY_VERIFICATION.md`).

## 3. Public repository presentation review (nothing changed, nothing published)

| # | Area | Finding | Severity for publication | Action (your decision) |
|---|---|---|---|---|
| 1 | README status | The banner says 1.0.0 is "not tagged, pushed or published" and that A11/A18 are pending. There is no claim of human approval or public release | OK | Update the banner only when it stops being true (walkthrough step 0a) |
| 2 | README figures | The test table and "CI status" give the frontend-enhanced candidate's figures (1148 tests; 95.81% / 90.31%). They are labelled correctly but outdated: 1.0.0 is 1,196 tests, 95.80% line, 90.45% branch | Should fix | Update in the step 0a commit. The packages and the A16 record change with it |
| 3 | AI disclosure | The README says nothing about AI assistance; only the academic report declares it. `CONTRIBUTING.md` "Agent ownership (Claude Code ↔ Codex)" is outdated: owner decision A10 made Claude Code the sole engineering agent, and Codex was never involved | **Should fix before publication** | Add a short README statement: all code, tests and documents were produced by Claude Code under the owner's direction, with internal self-review only. Correct the `CONTRIBUTING.md` section |
| 4 | Architecture | README diagram (Mermaid, renders on GitHub) and `ARCHITECTURE.md` §0 "as built" | OK | — |
| 5 | Syllabus traceability | 190 topics: 62 VERIFIED, 2 DEMONSTRATED, 39 DOCUMENTED, 10 IN_PROGRESS, 77 NOT_STARTED. The generator check passes (A14) | OK | — |
| 6 | Catalogue | The README lists 36 experiments and 5 faults. This matches `linuxforge coverage` | OK | — |
| 7 | Screenshots and dashboard | 1.0.0 screenshots and `docs/frontend/` exist but are not linked from the README | Optional | Link `docs/release/final/screenshots/` |
| 8 | License and attribution | Apache-2.0 `LICENSE`; package metadata `License-Expression: Apache-2.0`. Runtime dependencies (SBOM, 15 components) are MIT, BSD, ISC and PSF, all compatible; none needs a NOTICE. Lab images are built locally and not distributed. Development-only tools (Playwright, axe) are not redistributed | OK | — |
| 9 | Contribution instructions | `CONTRIBUTING.md` describes the internal campaign workflow, not how outsiders contribute | Optional | Add a short note on external contributions, or state that none are accepted (the project is completed and time-bounded) |
| 10 | CI documentation | The README and workflow say truthfully that CI has never run on GitHub. Actions are pinned by tag, which is a stated limitation | OK | After publication, record the hosted run (walkthrough step 6) |
| 11 | Release notes and versions | The package, `--version`, wheel metadata, `RELEASE_NOTES.md` and `CHANGELOG.md` all say 1.0.0, "unreleased". The academic report says `1.0.0rc1` (an A19 item) | OK | — |
| 12 | Educational scope and limitations | Scope and maintenance statement present; `LIMITATIONS.md` and `SECURITY.md` are linked | OK | — |
| 13 | Vulnerability reporting | `SECURITY.md` asks reporters to contact the owner privately | Optional | Consider enabling GitHub private vulnerability reporting, a repository setting |
| 14 | Demo recording | REL-01 asks for a "real demo recording"; only a scripted terminal transcript exists | Optional | The A20 rehearsal record can serve this, if you choose |

## 4. Decisions

| Decision | Verdict | Basis |
|---|---|---|
| **Implementation qualification** | **QUALIFIED** | G7 r3 on the clean `a4366b7`: 16 PASS, 0 FAIL; `make check` 1196/1196; 61 defects, all closed; reproducible packages; HEAD unchanged in code |
| **Independent review readiness** | **READY FOR HANDOVER** | The kit verifies (`HANDOVER_SHA256SUMS`). Hand over the kit plus `FINAL_HUMAN_ACCEPTANCE_GUIDE.md`, `INDEPENDENT_REVIEW_CHECKLIST.md` and `HUMAN_REVIEW_RESULT_FORM.md` as separate attachments. No reviewer has been appointed, and no review has started |
| **Personal acceptance readiness** | **READY FOR YOU TO ACT; NOT MET** | A19: complete the report, check sections, render (reference render: 22 pages). A20: perform and record the narrated rehearsal |
| **Public repository readiness** | **NOT READY** | §3 items 2 and 3 should be fixed first (step 0a). Hosted CI has never run |
| **Release publication readiness** | **NOT READY; BLOCKED** | A11 and A18 are release blockers (A01-A18) and are CONDITION. Publication needs your explicit authorization for each step of `GUARDED_PUBLICATION_WALKTHROUGH.md` |

## 5. Stopped at the human acceptance boundary

Nothing was pushed, tagged or published, and repository visibility is unchanged. The next actions are yours:
1. Appoint the reviewer(s) and send the kit.
2. Complete A19 and A20.
3. Decide on §3.
4. Later, authorize the publication steps one by one.
