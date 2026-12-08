# Contributing to LinuxForge 1.0

LinuxForge is a fixed-scope, seven-day educational project with no planned future development. Contributions
during the campaign follow the rules below; after release the repository is archived as a completed project.

## Version-control strategy
**Repository.** Private GitHub repository, `origin = https://github.com/Aditya123130/LinuxForge.git`. Nothing is
pushed, tagged, released or made public without the owner's explicit per-action approval.

**Branches.**
| Branch | Purpose |
|---|---|
| `main` | Always passing tests; one merge per completed gate. Starts with the Phase 0 baseline commit |
| `day<N>/<topic>` | Work for a campaign day (e.g. `day1/core`, `day3/lab`). Merged into `main` locally with `--no-ff` once the day's gate passes |
| `review/<gate>` | Codex review notes, if kept separate (`reviews/` directory only) |

No long-lived feature branches; no rebasing of `main`.

**Commits.**
- Small, single-purpose; imperative subject ≤ 72 chars with a scope prefix: `core:`, `cli:`, `exp:`, `lab:`, `fault:`, `bench:`, `docs:`, `test:`, `ci:`, `trace:`.
- Body says *why* and names requirement IDs (`Implements CORE-007, NEG-09`).
- Never commit failing tests to `main`; never commit generated matrices without running `python3 docs/phase0/build_matrices.py --check`.
- Commit identity is configured locally for this repository.

**Tags and releases.** One annotated tag `v1.0.0` at G7 if the decision is GO or CONDITIONAL GO, created only on
approval. No pre-release tags. Release artifacts (wheel, sdist, checksums) are attached only with approval.

**Never tracked** (`.gitignore`): the governing PDFs, `*:Zone.Identifier`, virtual environments, caches, credentials
and keys, lab TLS material, run evidence (except `evidence/sample_verified_run/`), SQLite history, logs, VM images and
disk files, and the unredacted Phase 0 probe. Before each commit: `git status --short --ignored` review and a grep for
personal identifiers (hostname, username, host IP).

## Agent ownership (Claude Code ↔ Codex)
| Area | Writer | Reviewer |
|---|---|---|
| `src/`, `experiments/`, `fault_scenarios/`, `laboratories/`, `scripts/`, `tests/`, `benchmarks/`, `dashboard/`, `docs/`, root documents | Claude Code | Codex |
| `reviews/` | Codex | Owner |
| Approvals, scope decisions, `git push`, releases | Owner | — |

- One writer per file at a time. Before starting, read `PROGRESS_TRACKER.md`; record the work in progress there.
- Codex does not edit implementation files; findings go to `reviews/<gate>-<topic>.md` with severity, file:line and reproduction. Claude applies fixes and links the review ID in the commit.
- Disagreements are recorded in the review file and decided by the owner.

## Quality bar for every change
`make lint test` passes; new behaviour has a test; new scripts pass `bash -n` and ShellCheck; safety-relevant code has
a negative test; traceability regenerated if requirements/status changed; no fabricated numbers.
