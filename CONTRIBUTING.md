# Contributing to LinuxForge 1.0

LinuxForge 1.0.0 is a completed, fixed-scope educational project (ETL403 Skill Lab – Linux) with no planned feature
development. Issues reporting a reproducible defect are welcome; feature requests are out of scope.

## How LinuxForge was developed
- **Human direction.** The project owner (the student) set the scope, made every approval decision and controlled
  every privileged or outward-facing action (push, tag, publication).
- **AI-assisted engineering.** Claude Code, an AI coding agent, was used extensively for implementation, testing
  and documentation under the owner's direction. It was the original engineering agent. The owner subsequently authorized Codex for repository professionalization, independent execution of checks and narrowly necessary maintenance fixes on 2026-12-09. This does not replace independent human review.
- **Review.** Every engineering review was an internal self-review. A separate AI-assisted source review found
  LF-REV-001..005, all corrected with regression tests (`FINAL_REVIEW_FINDINGS_CLOSURE.md`). Neither is an
  independent human review; that review (acceptance items A11 and A18) is still pending.

## Reporting a defect or a security problem
- **Defects:** open an issue with the LinuxForge commit, the exact command, the expected and the observed behaviour,
  and the evidence bundle if there is one (`linuxforge verify-evidence` it first).
- **Security problems:** do not open a public issue; follow [SECURITY.md](SECURITY.md).
- Never test against systems you do not own, and never run LinuxForge as root.

## Version-control strategy
**Repository.** `origin = https://github.com/Aditya123130/LinuxForge.git`. Tags and releases are created only with
the owner's explicit approval.

**Branches and review.** `main` holds the last verified code. Use short-lived, descriptive topic branches for documentation corrections or reproducible defect fixes. Submit a pull request describing the change, tests and effect on release evidence; do not merge or publish a new release until the relevant checks and approvals are complete.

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

## Quality bar for every change
`make lint test` passes; new behaviour has a test; new scripts pass `bash -n` and ShellCheck; safety-relevant code has
a negative test; traceability regenerated if requirements/status changed; no fabricated numbers.

## Documentation changes

Keep the README concise, use the [Wiki](https://github.com/Aditya123130/LinuxForge/wiki) for guides once publication is confirmed, and retain source evidence under [docs](docs/README.md). Verify commands before describing them as successful. Wiki edits use a separate Git repository and need owner approval before publication. Never duplicate immutable evidence into a guide or change historical source identities.
