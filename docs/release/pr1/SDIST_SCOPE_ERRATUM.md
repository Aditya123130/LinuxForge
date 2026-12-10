# Sdist scope and source-identity erratum

Confirmed 2026-12-10 during verification of published PR #1 head `4a92966401daf3b816f5a54e14c0f54af9f1e3f2`. This is an AI-assisted packaging examination, not an independent human review.

## What was wrong

The sdist include list used the unanchored path pattern `README.md`. Hatchling matches that basename at nested paths as well as the repository root. Consequently the validation report `docs/release/pr1/README.md` was included in the source distribution. Updating that report changed the sdist even though application source and root package metadata were unchanged.

The previously recorded package source `b7831332acb0e848879567f4da9fdbfc68dbbb01` and its hashes remain valid for that source. They do not identify the published `4a92966` sdist. The assertion that the subsequent record commit changed no packaged inputs was incorrect. The same unanchored-pattern risk applies to earlier record-only equivalence assumptions; historical hashes must remain tied to their declared source.

| Source and artifact | SHA-256 |
|---|---|
| Wheel, both b783133 and 4a92966 | `503a5dd096b48ad7adc93d1074f3eee8f5c79782a2981ec00928d3d79cc0fd4a` |
| Historical b783133 sdist | `29362eb00663925b1cca4a0c4dcc2913dbd99118a102b850529eb39b09569203` |
| Published 4a92966 sdist rebuilt from a fresh public clone | `85926074889fcef4015a446e97299f5aef108dff879f14c09157d260ad25a819` |

Both source distributions contain 209 members. Their sole content difference is the validation README; the gzip epoch and Hatchling 1.33.0 backend are the same. No runtime-code difference caused the mismatch. The discrepancy is an artifact-identity/documentation defect, not a failed hosted test.

## Minimal correction

Anchor the sdist README entry as `/README.md`. The root README remains package metadata and distribution content. Explicitly selected runtime source, catalogue, Bash scripts and laboratory assets remain included; incidental qualification records are excluded. The wheel layout and public application APIs are unchanged.

Two real-build regression tests demonstrate the defect and correction. Before the configuration change both fail: the nested review README is present, and changing it changes the archive hash. The corrected policy must retain the root README/runtime assets, leave the archive hash unchanged after modifying an unrelated review record, and change the hash when the packaged root README changes.

This correction is prepared on the separate local `fix/pr1-sdist-scope` branch. It must not be pushed over the owner-approved `4a92966` without a new exact-candidate approval. Any corrective head requires fresh hosted CI. The existing six green hosted jobs apply only to `4a92966`; that head remains NO-GO for merging until the identity issue is corrected.

## Evidence boundaries

Historical package and review-archive records are preserved rather than relabelled. Corrected-source package identities and local verification are recorded separately after execution. A11/A18 independent human reviews remain pending. No merge, official tag/release, Wiki publication or 2.0 implementation is authorized by this correction.

## Executed local correction checks

Corrective build/test source: `76562c0a993134471b3961acff25243f40b56f1b`, tree `3c16e1350b72bc1d76198dd10ad3c7b86e020ebc`. The full local gate passed **1200 tests, zero failed/skipped**, including 37 rootless Docker and 26 browser tests; one intentional deprecated TLS negative-probe warning remains. Local `make ci` passed **1163 tests, 37 deselected**, in 106.27 seconds. The two added regression tests failed before the correction and passed after it.

Two corrected builds were byte-identical under SOURCE_DATE_EPOCH=1700000000, using Hatchling 1.33.0. The root README and runtime assets remain included; qualification READMEs are excluded. The wheel is byte-identical to the approved published candidate. The corrected source distribution installed into a fresh virtual environment and passed version/list/inspection, EXP-001, packaged Bash EXP-043 and evidence verification outside the checkout.

Current corrective hashes and full counts are in [SDIST_SCOPE_PACKAGE_IDENTITY.json](SDIST_SCOPE_PACKAGE_IDENTITY.json), [SDIST_SCOPE_SHA256SUMS](SDIST_SCOPE_SHA256SUMS) and [SDIST_SCOPE_VALIDATION.json](SDIST_SCOPE_VALIDATION.json). They are separate from the historical b783133 and published 4a92966 hashes. The subsequent documentation-record commit must be rebuilt once more to prove that updating these records no longer changes the sdist. Hosted CI for a corrective head remains unexecuted until a separately authorized push.
