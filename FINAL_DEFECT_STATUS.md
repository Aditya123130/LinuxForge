# LinuxForge 1.0.0: final defect status

**Source of truth.** `DEFECT_CLOSURE_MATRIX.csv` has 55 rows. Each row records:
- severity;
- where the defect was found;
- the affected requirement;
- the root cause;
- the correction commit;
- the regression evidence;
- the status.

All original rows are preserved unchanged. The final campaign appended two rows.

**Open defects: 0.** No Critical defects were ever recorded. None of the 4 High defects is open.

## By origin and severity

| Origin | High | Medium | Low-Medium | Low | Total |
|---|---|---|---|---|---|
| D1 | | 5 | | 1 | 6 |
| D2 | 1 | 1 | | 2 | 4 |
| D3 | 1 | | | 3 | 4 |
| D4 | 2 | 1 | | 1 | 4 |
| D5 | | 1 | | 2 | 3 |
| D6 | | | | 2 | 2 |
| D7 | | | | 2 | 2 |
| HRD (Days 1-5 hardening audit) | | 8 | 2 | 18 | 28 |
| FIN (final 1.0.0 qualification) | | 2 | | | 2 |
| **Total** | **4** | **18** | **2** | **31** | **55** |

## Found in the final campaign

| ID | Severity | Found by | Summary | Correction | Regression |
|---|---|---|---|---|---|
| FIN-DEF-001 | Medium | Fresh-clone check of the release evidence | `stdout.log`/`stderr.log` of the 6 representative bundles were git-ignored, so a clone or archive could not verify them | `36bee53` | `tests/regression/test_tracked_evidence_complete.py`: fails on `34aa28d`, passes after |
| FIN-DEF-002 | Medium | Focused review of the status model | A definition with only optional assertions could report PASS while its only check failed | `086ce87` | `tests/regression/test_status_needs_a_mandatory_check.py` (2 tests) |

## Reviewed in the final campaign without a new defect

Each area was examined and its negative behaviour exercised. No defect was found:
- generic cleanup versus the persistent lab (both labels required);
- the rootless-only Docker check;
- the LAMP registry under 12 negative probes;
- the TLS floor;
- secret handling;
- redaction of every bundle file;
- recovery status paths.

Records are in `docs/release/human_review/SECURITY_TEST_EVIDENCE.md`.

## Not a defect, recorded for the release decision

**A16 false CONDITION.** G7 looked for one fixed quick-start record path, so a later passing record was ignored. Fixed in `37d75da`. This was a gate-script issue, not a product defect.

**Outstanding.** Independent review may produce new findings. They go to `docs/release/human_review/REVIEW_FINDINGS.csv` and then into this matrix.
