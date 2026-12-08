# LinuxForge 1.0

**Build. Break. Recover. Verify.** A reproducible Linux experimentation, controlled fault-injection, recovery
benchmarking and automated validation tool for the ETL403 Skill Lab – Linux course.

> **Status: Phase 0 (planning) complete, awaiting approval. No code exists yet.** Nothing in this repository is
> implemented, verified, benchmarked or tested beyond the Phase 0 environment probes. All metrics below are targets,
> not results.

## What it will do
- Run declarative experiments (YAML, registered handlers only — no arbitrary shell) on three backends: native read-only inspection, disposable Docker labs, and a disposable Rocky Linux VM for privileged topics.
- Inject controlled faults into project-owned resources and measure detection and recovery.
- Produce checksummed evidence bundles and an offline HTML report.
- Map every ETL403 syllabus topic to an experiment, script, guided demonstration or case study with an honest status.

## Targets (minimum / target / stretch)
Verified experiments 30 / 45 / 60 · Bash scripts 15 / 25 / 25 · Fault scenarios 5 / 8 / 10 · Tests 70 / 120 / 150+
· Benchmark campaigns 3 / 5 / 8 · Backends 2 / 2 / 3 · Syllabus units 6 · Practical categories 13.

## Planning documents
| Document | Purpose |
|---|---|
| [PROJECT_CHARTER.md](PROJECT_CHARTER.md) | Mission, scope, exclusions, roles |
| [MASTER_EXECUTION_PLAN.md](MASTER_EXECUTION_PLAN.md) | Seven-day schedule, gates, critical path, descope ladder, document mapping |
| [REQUIREMENTS_MATRIX.md](REQUIREMENTS_MATRIX.md) / [.csv](REQUIREMENTS_MATRIX.csv) | All 409 requirements with priority, environment class, status |
| [SYLLABUS_TRACEABILITY_MATRIX.md](SYLLABUS_TRACEABILITY_MATRIX.md) / [.csv](SYLLABUS_TRACEABILITY_MATRIX.csv) | 190 syllabus topics → requirements, experiments, coverage |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Architecture review, decisions, proposed plan changes |
| [ENVIRONMENT_READINESS.md](ENVIRONMENT_READINESS.md) | Evidence-based assessment of the Ubuntu WSL host |
| [RISK_REGISTER.md](RISK_REGISTER.md) | Risks, mitigations, owners |
| [ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md) | Status definitions, tiers, gates G1–G7, release gates A01–A20 |
| [SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md) | Authorization tiers, forbidden actions, stop conditions |
| [TEST_STRATEGY.md](TEST_STRATEGY.md) | Tests, CI, benchmark method, evidence preservation |
| [DAY_01_EXECUTION_PLAN.md](DAY_01_EXECUTION_PLAN.md) | First implementation day |
| [PROGRESS_TRACKER.md](PROGRESS_TRACKER.md) | Gate ledger and current state |
| [PHASE_0_FINAL_REPORT.md](PHASE_0_FINAL_REPORT.md) | Phase 0 findings and GO / CONDITIONAL GO / NO-GO decision |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Version-control strategy and agent ownership |

Phase 0 evidence and tools: [`docs/phase0/`](docs/phase0/).

## Governing specifications
The master development plan and the ETL403 syllabus PDF are kept locally and are intentionally **not** tracked in
Git; their SHA-256 checksums are in `docs/phase0/pdf_checksums.sha256`.

## Scope and maintenance
Educational software, not production-ready and not a hardened sandbox. LinuxForge is a completed, time-bounded
project: no feature roadmap, LTS or support is planned.

## License
Apache License 2.0 — see [LICENSE](LICENSE).
