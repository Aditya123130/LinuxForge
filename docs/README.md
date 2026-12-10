# Technical documentation

The [README](../README.md) provides installation and a product overview. This index is the entry point for LinuxForge 1.0 technical documentation, source identities and original verification evidence.

| Area | Retained technical records |
|---|---|
| Architecture | [Architecture](../ARCHITECTURE.md), [limitations](../LIMITATIONS.md) |
| Safety | [Security policy](../SECURITY.md), [safety boundaries](../SAFETY_BOUNDARIES.md), [human security review package](release/human_review/README.md) |
| Current cleanup PR | [PR #1 validation and source identity](release/pr1/README.md), [current release gate status](../FINAL_RELEASE_GATE_STATUS.md) |
| Earlier maintenance candidate | [Validation of 370ca95](release/maintenance/README.md), including the preserved package/archive identities |
| Historical qualification | [Test summary](../FINAL_TEST_SUMMARY.md), [coverage](../FINAL_COVERAGE_SUMMARY.md), [acceptance matrix](../FINAL_ACCEPTANCE_MATRIX.csv), [original release records](release/final/) |
| Evidence | [Tracked run bundles](release/evidence/), [benchmark raw trials](day5/benchmarks/INDEX.md), [screenshots and provenance](release/final/screenshots/README.md) |
| Review | [Human handover guide](../FINAL_HUMAN_ACCEPTANCE_GUIDE.md), [review checklist](../INDEPENDENT_REVIEW_CHECKLIST.md), [historical release artifacts](../FINAL_RELEASE_ARTIFACTS.md) |
| Development | [Contribution guide](../CONTRIBUTING.md), [test strategy](../TEST_STRATEGY.md), [frontend design](frontend/DESIGN_SYSTEM.md) |
| Experiments | [VM-only guided storage](experiments/vm_storage.md), [case studies](case_studies/), [syllabus traceability](../SYLLABUS_TRACEABILITY_MATRIX.md), [requirements](../REQUIREMENTS_MATRIX.md) |
| Release | [Release notes](../RELEASE_NOTES.md), [changelog](../CHANGELOG.md), [academic scope](release/ACADEMIC_SCOPE.md) |
| History | [Development archive and path map](history/development/README.md), [original gate transcripts](day1/), [later qualification transcripts](day7/) |

Historical measurements retain their original source revisions and manifests. They are not new execution claims. Bare historical paths describe the original tree; the archive index provides current navigation. A11/A18 remain pending human review; A19/A20 are private owner deliverables.

```text
src/linuxforge/       Existing CLI, engines, backends and reporting
experiments/          Fixed YAML catalogue and suites
laboratories/         Compose configuration and container build sources
scripts/              Verification helpers and Bash laboratory scripts
tests/                Unit, integration, CLI, security, regression, Docker and browser checks
docs/release/         Review handover, immutable evidence and maintenance verification
docs/history/         Archived planning, development and audit records
docs/day*/            Original gate transcripts and measured datasets
```
