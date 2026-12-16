# LinuxForge 1.0.0: independent human review package (A11 and A18)

This directory is for a **qualified human reviewer who did not build LinuxForge**. It supports two reviews:
- **A11:** a security review.
- **A18:** a code review.

The acceptance criteria are in `docs/release/qualification/ACCEPTANCE_CRITERIA.md` §4. Neither review has taken place. **Nothing here is a review result.** Every conclusion field is blank until the reviewer fills it in.

**Exact source to review.** The ZIP is self-identifying: its comment is the full commit hash, and its contents reconstruct the git tree hash (`REVIEWER_INSTRUCTIONS.md` §1). The archive's own SHA-256 cannot be inside the archive. The owner therefore sends it separately, together with two records written after the archive was built, `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` and `review_archive_manifest.txt`. All three come in a handover kit next to the ZIP, listed in `HANDOVER_SHA256SUMS`. None of them is needed to verify the source; they are a cross-check (LF-REV-004).

| File | Purpose | Review |
|---|---|---|
| [REVIEWER_INSTRUCTIONS.md](REVIEWER_INSTRUCTIONS.md) | Start here: setup, source verification, what is safe to run, how to record findings | both |
| [SECURITY_REVIEW_SCOPE.md](SECURITY_REVIEW_SCOPE.md) | What A11 covers and does not cover | A11 |
| [THREAT_MODEL.md](THREAT_MODEL.md) | Assets, actors, trust boundaries, threats, and the claims made | A11 |
| [SECURITY_ARCHITECTURE.md](SECURITY_ARCHITECTURE.md) | Where each security control lives (points to `docs/architecture.md` and `SECURITY.md`) | A11 |
| [SECURITY_CONTROLS_MATRIX.csv](SECURITY_CONTROLS_MATRIX.csv) | Control → source files → tests → reproduction command | A11 |
| [SECURITY_TEST_EVIDENCE.md](SECURITY_TEST_EVIDENCE.md) | Negative tests to reproduce: commands, expected behaviour, existing records | A11 |
| [HISTORICAL_SECURITY_FINDINGS.md](HISTORICAL_SECURITY_FINDINGS.md) | Earlier internal findings and how they were closed | A11 |
| [SECURITY_REVIEW_CHECKLIST.md](SECURITY_REVIEW_CHECKLIST.md) | Checklist for the security reviewer (blank) | A11 |
| [CODE_REVIEW_CHECKLIST.md](CODE_REVIEW_CHECKLIST.md) | Architecture, module inventory and the A18 questions (blank) | A18 |
| [REVIEW_FINDINGS.csv](REVIEW_FINDINGS.csv) | Findings register for both reviews (header only) | both |
| [REVIEWER_ATTESTATION_TEMPLATE.md](REVIEWER_ATTESTATION_TEMPLATE.md) | Attributable conclusion tied to the exact source (blank) | both |

**About the internal reviews.** All earlier review passes were internal self-reviews by Claude Code, the agent that wrote the code. They do not satisfy A11 or A18 and are provided only as context.

Paths in these documents describe the current repository. The review archive built from `46e7808` uses the earlier layout; the [history index](../../history/README.md#paths-in-old-records) maps old paths to current ones.
