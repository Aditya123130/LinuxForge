# Contributing to LinuxForge

LinuxForge 1.0 is a completed educational project with a fixed scope. Maintenance contributions are welcome:

- reproducible bug reports and fixes;
- documentation corrections;
- tests for existing behaviour.

New experiments, fault scenarios, backends or services are outside the 1.0 scope. Please do not open pull requests for them.

## Report a problem

- **Bug:** open an issue with the version or commit, the exact command, what you expected and what happened. If there is an evidence bundle, run `linuxforge verify-evidence` on it first and say what it printed.
- **Security problem:** do not open an issue. Follow [SECURITY.md](SECURITY.md#reporting-a-vulnerability).

Never test against systems you do not own, and never run LinuxForge as root.

## Make a change

1. Create a short-lived branch from `main`. [Development](docs/development.md) explains the setup and the repository layout.
2. Keep the change small. A fix needs a test that fails without it; safety-relevant code also needs a negative test.
3. Run `make check`. If you cannot run the Docker or browser tests, run `make ci` and say what was skipped.
4. Open a pull request that says what changed, why, and which checks you ran.

Commit subjects are imperative, at most 72 characters, with a prefix such as `core:`, `cli:`, `lab:`, `ui:`, `docs:`, `test:`, `build:` or `ci:`.

## Rules that protect the project

- YAML definitions may only use registered operations. No shell strings, `shell=True` or unbounded commands.
- Do not weaken a [safety boundary](docs/safety-boundaries.md) or remove a security test.
- Do not edit `docs/evidence/` or `docs/history/`. They are records.
- Edit `scripts/build_matrices.py`, not the generated files in `docs/traceability/`.
- Do not commit credentials, host names, user names, IP addresses, disk images, or your own run evidence.
- Never report a result that was not measured. A skipped test is not a passed test.

Tags, releases and package uploads are made only by the project owner.

## How LinuxForge was developed

- **Direction.** The project owner set the scope, made the approval decisions and controlled every privileged or public action.
- **AI-assisted engineering.** Claude Code did the original implementation, testing and documentation, and later the report and repository redesign. Codex did an authorized round of repository maintenance and validation.
- **Review.** Engineering reviews were internal self-reviews. A separate AI-assisted review found LF-REV-001 to LF-REV-005, all [corrected with regression tests](docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md). None of this is an independent human review; A11 and A18 are still pending.

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).
