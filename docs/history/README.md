# Project history

Archived records of how LinuxForge 1.0 was planned, built and checked. They describe the repository at the time they were written and are **not** current documentation. For that, start at the [documentation index](../README.md).

| Directory | Contents |
|---|---|
| [development](development/README.md) | Plans, daily reports, audits and the progress ledger |
| [phase0](phase0/README.md) | Environment probes and their tools |
| [day1](day1/) to [day7](day7/) | Verification transcripts of each milestone |
| [hardening](hardening/) | Requalification after the internal security audit |
| [frontend](frontend/FRONTEND_REPORT.md) | First report redesign, with before and after screenshots |
| [maintenance](maintenance/README.md), [pr1](pr1/README.md) | Validation records of the first repository cleanup |

## Paths in old records

File contents were not changed when files moved, so old records name old paths:

| Old path | Current path |
|---|---|
| `docs/day1` to `docs/day7`, `docs/hardening`, `docs/phase0`, `docs/frontend` | The same name under `docs/history/` |
| `docs/release/pr1`, `docs/release/maintenance` | `docs/history/pr1`, `docs/history/maintenance` |
| `docs/day5/benchmarks` | `docs/evidence/benchmarks` |
| `docs/release/evidence` | `docs/evidence/runs` |
| `docs/day7/DEMO_RUNBOOK.md`, `docs/frontend/DESIGN_SYSTEM.md` | `docs/demo-runbook.md`, `docs/design-system.md` |
| `docs/experiments/vm_storage.md` | `docs/vm-storage-guide.md` |
| `docs/phase0/build_matrices.py` | `scripts/build_matrices.py` |
| `ARCHITECTURE.md`, `LIMITATIONS.md`, `SAFETY_BOUNDARIES.md`, `TEST_STRATEGY.md` | `docs/architecture.md`, `docs/limitations.md`, `docs/safety-boundaries.md`, `docs/test-strategy.md` |
| `RELEASE_NOTES.md` | `docs/release/release-notes.md` |
| `REQUIREMENTS_MATRIX.*`, `SYLLABUS_TRACEABILITY_MATRIX.*`, `DEFECT_CLOSURE_MATRIX.csv` | `docs/traceability/` |
| `ACCEPTANCE_CRITERIA.md`, `RELEASE_*.md`, most `FINAL_*` files | `docs/release/qualification/` |
| Reviewer handovers, checklist and result form | `docs/release/human_review/` |

## Checksums

`phase0/SHA256SUMS` was written on 2026-12-08. It still verifies every Phase 0 record except `build_matrices.py`, a generator that is maintained and now lives in `scripts/`, and the unredacted original probe, which is kept only on the author's machine. In `day1/SHA256SUMS`, the index `EVIDENCE_INDEX.md` was edited later; every transcript still matches.
