# A11: security review handover

> Historical qualification/archive identities below are preserved. Current documentation maintenance has a separate [validation and artifact record](../../history/pr1/README.md); do not apply an old package or archive hash to the changed tree.

**Status of A11: CONDITION.** No independent security review has taken place. All security work so far is internal self-review by the engineering agent (Claude Code). It does not satisfy A11.

## What the owner hands to the reviewer

1. **The handover kit**, from `dist/review/`:
   - `LinuxForge_1.0.0_Independent_Review_Source.zip` and its `.sha256`;
   - `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` and `review_archive_manifest.txt`, copied next to the ZIP because they are written after it and cannot be inside it (LF-REV-004);
   - `HANDOVER_SHA256SUMS` over all four.

   Also tell the reviewer the archive SHA-256 through a second channel. The reviewer can verify the source from the ZIP alone (`REVIEWER_INSTRUCTIONS.md` §1). Alternatively, read access to the repository at that commit.
2. **The starting point.** `docs/release/human_review/README.md`, then `REVIEWER_INSTRUCTIONS.md`.

## The package (`docs/release/human_review/`)

| File | Contents |
|---|---|
| `SECURITY_REVIEW_SCOPE.md` | 16 in-scope areas; what is out of scope |
| `THREAT_MODEL.md` | Assets, actors, trust boundaries, threats T1-T16 with claimed mitigations, accepted limitations |
| `SECURITY_ARCHITECTURE.md` | The four entry points for untrusted input; where effects leave LinuxForge |
| `SECURITY_CONTROLS_MATRIX.csv` | 25 controls → source → tests → reproduction command → environment. All 43 test references collect |
| `SECURITY_TEST_EVIDENCE.md` | Commands, expected results, and internal observations (including 12 LAMP negative probes) |
| `HISTORICAL_SECURITY_FINDINGS.md` | 4 High and the security-relevant Medium defects, with corrections |
| `SECURITY_REVIEW_CHECKLIST.md` | 27 blank items |
| `REVIEW_FINDINGS.csv` | Header only |
| `REVIEWER_ATTESTATION_TEMPLATE.md` | Blank |

## Safety for the reviewer

| Kind of test | Environment needed |
|---|---|
| Unit, security, regression and CLI tests; native experiments | None beyond Python. Safe on any Linux workstation |
| Docker tests, the lab, FLT-01 and FLT-10 | Rootless Docker |
| VM, storage, SELinux and firewall work | Not required. Nothing in the review asks for it |

## What closes A11

1. A completed attestation for the reviewed commit.
2. Every Critical or High finding corrected with a regression test and re-inspected by the reviewer.
3. The owner records the result in `docs/release/qualification/RELEASE_ACCEPTANCE.md`.

If a correction changes the source, the release must be requalified (G7) on the new commit. The engineering agent must not complete the attestation or classify the reviewer's findings for them.
