# LinuxForge 1.0 — Project Charter

| | |
|---|---|
| Project | LinuxForge 1.0 — reproducible Linux experimentation, controlled fault injection, recovery benchmarking and automated validation |
| Course | ETL403 Skill Lab – Linux, SIES Graduate School of Technology |
| Governing documents | `LinuxForge_1.0_Master_Development_Plan-1.pdf` (MDP), `Skill Lab - Linux.pdf` (SYL); kept locally, untracked; SHA-256 in `docs/phase0/pdf_checksums.sha256` |
| Duration | Fixed seven-day campaign after Phase 0 approval. No later versions, LTS or maintenance |
| License | Apache-2.0 (`LICENSE`, canonical text) |
| Repository | Private GitHub repository (origin configured, nothing pushed) |
| Charter status | Proposed at the Phase 0 gate; effective on the project owner's approval |

## 1. Mission
Build a small, finished, understandable tool that runs Linux experiments, checks actual behaviour, injects
controlled faults, measures recovery and produces reproducible, checksummed evidence (MDP p.1, p.3). Motto: *Build.
Break. Recover. Verify.*

## 2. Objectives
1. Cover the complete ETL403 syllabus — 6 units, 13 practical categories — with an honest coverage status per topic (`SYLLABUS_TRACEABILITY_MATRIX.md`).
2. Deliver a technically credible open-source portfolio project: tested, safe by construction, with real evidence and no inflated claims.

## 3. Scope (fixed targets, MDP p.3)
| Metric | Minimum (release) | Target | Stretch |
|---|---|---|---|
| Verified experiments (of 60 definitions) | 30 | 45 | 60 |
| Bash scripts (of 25) | 15 | 25 | 25 |
| Verified fault scenarios (of 10) | 5 | 8 | 10 |
| Meaningful automated tests | 70 | 120 | 150+ |
| Benchmark campaigns (of 8) | 3 | 5 | 8 |
| Tested backends | 2 | 2 | 3 |
| Syllabus units mapped | 6 | 6 | 6 |
| Practical categories mapped | 13 | 13 | 13 |

Also fixed: 12 engineering subsystems (S01–S12), 20 release acceptance gates (A01–A20), 7 daily gates (G1–G7).
Full decomposition: `REQUIREMENTS_MATRIX.md` (409 requirements).

## 4. Exclusions (MDP p.3)
Production administration, SaaS, public hosting, AI features, custom kernel modules, distributed orchestration, a
full VM manager, long-term roadmap. Also excluded by this charter: any change to physical disks, Windows partitions,
host network/firewall/bootloader/accounts/services; paid cloud accounts; physical IoT hardware.

## 5. Roles
| Role | Holder | Responsibility |
|---|---|---|
| Project owner / approver | Repository owner (student) | Approves gates, privileged actions, scope changes, publication |
| Team | 2–3 students per MDP p.1 and SYL term work | Academic report, slides, demo, journal (outside the repo's guarantees) |
| Primary implementation agent | Claude Code | Implements, tests, documents, maintains `PROGRESS_TRACKER.md` |
| Independent reviewer | Codex | Architecture, code, security, regression and release-readiness review; writes reports under `reviews/`; does not edit implementation files |

## 6. Constraints and principles
- Safety over scope: reduce optional scope before safety or verification (MDP p.19).
- Evidence over claims: only executed, evidenced results count as verified. Statuses: IMPLEMENTED, VERIFIED, DEMONSTRATED, DOCUMENTED, BLOCKED.
- Feature freeze at the end of Day 5; Days 6–7 for verification, fixes, review and closure.
- Every privileged, destructive or outward-facing action requires explicit per-action approval (`SAFETY_BOUNDARIES.md`).
- Personal information is redacted from everything tracked in Git.

## 7. Success criteria
Release decision at G7 per `ACCEPTANCE_CRITERIA.md`: **GO** if A01–A18 pass; **CONDITIONAL GO** with only accepted
non-critical limitations; **NO-GO** on unresolved safety, functionality or reproducibility blockers, in which case a
clearly labelled educational snapshot is delivered instead (MDP p.20).

## 8. Maintenance statement (MDP p.21)
LinuxForge is a completed, time-bounded educational engineering project. No active feature development, LTS or
production support is planned. Supported claims refer to the verified release environment and date.
