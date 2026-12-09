# Documentation

LinuxForge 1.0.0 is organized around the software, its safety boundaries, verification, and review evidence. Historical development records are kept separately; they are not part of the quick-start workflow.

| Area | Start here |
|---|---|
| Overview and architecture | [Project README](../README.md), [architecture](../ARCHITECTURE.md), [limitations](../LIMITATIONS.md) |
| Security | [Security policy](../SECURITY.md), [safety boundaries](../SAFETY_BOUNDARIES.md), [security evidence](release/human_review/README.md) |
| Reproducible verification | [Final test summary](../FINAL_TEST_SUMMARY.md), [acceptance matrix](../FINAL_ACCEPTANCE_MATRIX.csv), [verified evidence](release/evidence/), [benchmark datasets](day5/benchmarks/INDEX.md) |
| Technical review and release | [Review handover](../FINAL_HUMAN_ACCEPTANCE_GUIDE.md), [review checklist](../INDEPENDENT_REVIEW_CHECKLIST.md), [release notes](../RELEASE_NOTES.md) |
| Study resources | [Syllabus traceability](../SYLLABUS_TRACEABILITY_MATRIX.md), [case studies](case_studies/) |
| Historical development record | [Development reports](history/development/), [original gate transcripts](day1/), [later gate transcripts](day7/) |

## Directory layout

```text
src/linuxforge/         Python application and CLI
experiments/            Allowlisted YAML experiment definitions
scripts/bash_lab/       Executable Linux laboratory scripts
laboratories/           Container and supporting lab configuration
tests/                  Unit, integration, security, regression and browser tests
docs/                   Guides, evidence, validation and archived history
.github/workflows/      Hosted CI
```

The original gate transcripts and historical records retain their dates and source revisions for auditability. They are not current release claims. **A11 and A18 remain pending independent human review.** Academic deliverables A19/A20 are separately owned by the student.
