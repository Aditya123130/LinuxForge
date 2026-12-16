# LinuxForge 1.0.0: release notes

- **Status:** **version 1.0.0, qualified; source published on GitHub; not yet released as a tagged final version.** The `v1.0.0` tag and GitHub release wait for the independent human reviews A11 and A18 and the owner's decision. Final qualification: G7 r4, 16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL (`docs/release/final/g7_verification_1.0.0_2026-12-09_r4.txt`).
- **Not done:** no tag, no GitHub release, no package-index upload.
- **Date:** 2026-12-09.
- **Licence:** Apache-2.0.

## What LinuxForge is

An educational Linux experimentation, controlled fault-injection, recovery-benchmarking and validation tool for the ETL403 Skill Lab – Linux course:
- Experiments are YAML data bound to a closed registry of 100 typed Python operations, with no shell.
- They run read-only on the host, inside an owned workspace, or in disposable rootless-Docker containers and a local Compose lab.
- Every run writes a checksummed evidence bundle with an offline HTML report.

## Verified on the release host

Ubuntu 26.04 LTS under WSL2, x86_64, CPython 3.12 / 3.13 / 3.14, rootless Docker 29.1.3:

| | Verified | Planned |
|---|---|---|
| Experiments | 36 | 60 |
| Bash lab scripts (numbered) | 25 (+2 helpers) | 25 |
| Fault scenarios | 5 (FLT-01, 02, 06, 07, 10) | 10 |
| Benchmark campaigns (3 warm-ups + 30 trials, raw CSV) | 7 | 8 |
| Automated tests | 1196 passed on 1.0.0 after the review corrections (line 95.80%, branch 90.45%); earlier: 1154 on the first 1.0.0 source, 1148 on the frontend-enhanced candidate, 1103 on the pre-frontend candidate | — |

Gates G1-G6 passed. G1-G5 were re-run after a retrospective adversarial audit (`docs/history/development/POST_AUDIT_GATES.md`). G7 evaluated A01-A20 on this candidate: 16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL (`docs/history/day7/g7_verification_2026-12-09_r2.txt`). On the final 1.0.0 source (`502a959`), G7 again gave 16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL (`docs/release/final/g7_verification_1.0.0_2026-12-09_r2.txt`). Three defects found in the final qualification are closed (`docs/release/qualification/FINAL_DEFECT_STATUS.md`). A separate AI-assisted review then reported LF-REV-001..004, and all four are corrected. On the corrected source (`a4366b7`), G7 r3 gave 16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL (`docs/release/final/g7_verification_1.0.0_2026-12-09_r3.txt`; `docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md`). The independent human reviews A11 and A18 have not yet taken place; their package is `docs/release/human_review/`. The recommendation and the owner decisions needed are in `docs/release/qualification/RELEASE_ACCEPTANCE.md`.

## Contents of the release

| Item | Where |
|---|---|
| Wheel and sdist | `dist/linuxforge-1.0.0-py3-none-any.whl`, `dist/linuxforge-1.0.0.tar.gz`. Built locally by `scripts/g7_verify.sh`; not published |
| Checksums | `docs/release/SHA256SUMS` |
| SBOM (runtime, CycloneDX 1.5) | `docs/release/sbom.cdx.json` |
| Dependency lock | `requirements.lock` (exact versions, not hashes) |
| Representative evidence | `docs/evidence/runs/`: six bundles (EXP-001, EXP-009, EXP-019, EXP-035, FLT-01, EXP-054), copied unchanged, checked for identity leaks, verified |
| Benchmark raw data | `docs/evidence/benchmarks/` |
| Documents | `README.md`, `docs/architecture.md`, `SECURITY.md`, `docs/limitations.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `LICENSE` |
| Academic deliverables | `private academic report (outside the software repository)`, `private academic presentation (outside the software repository)`, `docs/demo-runbook.md` |

## Install (from the built wheel)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install --no-deps dist/linuxforge-1.0.0-py3-none-any.whl
```

For the quick start, see `README.md`.

## Known limitations (summary; full list in `docs/limitations.md`)

- Verified on one host only. No claim is made for other distributions.
- Not implemented in 1.0:
  - class C laboratories: storage, SELinux, firewalld, VM networking;
  - optional legacy services;
  - 5 fault scenarios and BENCH-07.
- Hosted CI first runs when the source is published; see the repository's Actions tab. Its steps also run locally (`make ci`), and the full local gate passed.
- **No independent human review.** All engineering reviews, including the security audit, were internal self-reviews by the engineering agent. A separate AI-assisted source review found four issues (LF-REV-001..004). All four are corrected with regression tests and requalified (`docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md`), but that review is not an attestation. A11 and A18 still need an independent human reviewer.
- Workspace renames need `renameat2(RENAME_NOREPLACE)`. They are refused where it is unavailable.
- Evidence proves integrity, not authorship (it is not signed).
- Supply chain:
  - lock without hashes;
  - CI actions pinned by tag;
  - no vulnerability scan.

## Maintenance

LinuxForge is a completed, time-bounded educational engineering project. No active feature development, LTS or production support is planned. Supported claims refer to the verified release environment and date.
