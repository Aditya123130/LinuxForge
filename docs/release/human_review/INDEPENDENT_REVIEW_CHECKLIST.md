# Independent review checklist (A11 and A18)

**For:** the independent human reviewer.
**Mark each item:** OK, FINDING (ID), NOT EXAMINED or N/A. Nothing here is pre-filled.
**Detailed questions:** in the archive, in `docs/release/human_review/SECURITY_REVIEW_CHECKLIST.md` (A11, 27 items) and `CODE_REVIEW_CHECKLIST.md` §7 (A18, Q1-Q14). This page states what the acceptance criteria require and ties those checklists to them.

## The requirements (from `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv` and `docs/release/qualification/ACCEPTANCE_CRITERIA.md` §4)

| Gate | Criterion | Verification method as written | How it is met under the owner's Option B |
|---|---|---|---|
| A11 | No known high-severity safety defects | "Codex security review report" | Original owner decision A10 excluded Codex; the later maintenance authorization does not replace human review. The method remains an **independent human security review report** that states whether any Critical or High safety defect is open in the reviewed commit |
| A18 | Separate review pass | "Codex review reports for G3/G6/G7 with dispositions" | An **independent human code review** that covers the G3, G6 and G7 scope and gives a **disposition for every finding** |

Both are release blockers (`docs/release/qualification/ACCEPTANCE_CRITERIA.md` §4: A01-A18). Each stays CONDITION until the reviewer's own conclusion exists and every blocking finding is closed and re-inspected.

## 0. Identity (both reviews)

The values below identify the historical `46e7808` review ZIP. Use the separately recorded commit/tree/hash for a maintenance candidate; never mix the identities. See [maintenance validation](../../history/pr1/README.md).


| # | Item | Result |
|---|---|---|
| 0.1 | The archive SHA-256 equals the value given by the owner (`eca590ac…a5e1b8`) | |
| 0.2 | The ZIP comment is `46e7808d55b32814e848d6b9e9c6de3607e0b412` | |
| 0.3 | The reconstructed tree is `84bc84a65e7431ee79e7fe72f41a011ffc277ace` | |
| 0.4 | The commit and tree are recorded in the result form and on every finding | |

## A11: security review

| # | Item required by the criterion | Result |
|---|---|---|
| S1 | Scope read: `SECURITY_REVIEW_SCOPE.md` (in-scope areas and claims) and `THREAT_MODEL.md` (T1-T16) | |
| S2 | `SECURITY_REVIEW_CHECKLIST.md` items 1-27 each marked; items not examined are listed with a reason | |
| S3 | The six closed **High** defects re-inspected in the current code: D2-DEF-001, D3-DEF-001, D4-DEF-001, D4-DEF-002, LF-REV-001, LF-REV-002 (`docs/traceability/DEFECT_CLOSURE_MATRIX.csv`) | |
| S4 | LF-REV-003 (Medium, workspace rename) re-inspected | |
| S5 | At least the security, regression and hostile-parameter tests independently executed; commands and results recorded | |
| S6 | Any lab, LAMP or Docker checks run, or stated as not run (environment-specific) | |
| S7 | Every new finding recorded in `REVIEW_FINDINGS.csv` with a severity | |
| S8 | **Conclusion stated:** is any Critical or High safety defect open in commit the exact reviewed revision? | |

## A18: separate code review (G3, G6 and G7 scope, with dispositions)

| # | Gate | Its pass condition (`docs/release/qualification/ACCEPTANCE_CRITERIA.md` §3) | Records to compare | Result |
|---|---|---|---|---|
| R1 | G3 | Lab up twice from a clean state; EXP-033/034/035 VERIFIED; loopback-only ports; `lab down` leaves no labelled resource | `docs/history/day3/g3_verification_2026-12-08.txt`, `docs/history/hardening/g3_requalification_2026-12-09.txt`; code `src/linuxforge/lab/`, `src/linuxforge/backends/docker.py`, `src/linuxforge/operations/lab_services.py` | |
| R2 | G6 | 0 open Critical/High safety defects; ≥ 70 meaningful tests; clean install; CI steps pass locally | `docs/history/day6/g6_verification_2026-12-09_r2.txt`; `tests/`; `.github/workflows/ci.yml`, `Makefile` | |
| R3 | G7 | A01-A20 evaluated; decision recorded with evidence | `docs/release/final/g7_verification_1.0.0_2026-12-09_r3.txt`, `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv`, `docs/release/qualification/RELEASE_ACCEPTANCE.md` §8 | |
| R4 | All | `CODE_REVIEW_CHECKLIST.md` Q1-Q14 answered | | |
| R5 | All | The four LF-REV corrections reviewed for completeness and side effects (`docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md`) | | |
| R6 | All | **Disposition for every finding:** accepted and must be fixed / accepted as a stated limitation / rejected with reason / closed after re-inspection | | |

## What the reviewer delivers

1. `docs/release/human_review/HUMAN_REVIEW_RESULT_FORM.md`, completed and signed by the reviewer. The attestation template in the archive, `REVIEWER_ATTESTATION_TEMPLATE.md`, may be used as well.
2. `REVIEW_FINDINGS.csv` (it may be empty), with the dispositions.
3. This checklist, with every item marked.

The owner, not the engineering agent, records the outcome in `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv` and `docs/release/qualification/RELEASE_ACCEPTANCE.md`.
