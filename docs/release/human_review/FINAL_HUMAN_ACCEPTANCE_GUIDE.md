# LinuxForge 1.0.0: guide for the independent human reviewer (A11, A18)

This guide is for a qualified person who did not write or direct LinuxForge.

**Where it fits.**
- It is a short entry point. The detailed package is `docs/release/human_review/`, which is inside the archive. Start that package with `REVIEWER_INSTRUCTIONS.md`.
- The checklist is `docs/release/human_review/INDEPENDENT_REVIEW_CHECKLIST.md`, and the form for your conclusions is `docs/release/human_review/HUMAN_REVIEW_RESULT_FORM.md`. Both arrive with this guide as separate attachments.
- Nothing in these documents is a review result.

## 1. What LinuxForge is

LinuxForge is an educational command-line tool for the ETL403 Skill Lab – Linux course. Its motto is "build, break, recover, verify":
- It runs declarative **experiments**. These are YAML data bound to a closed registry of 100 Python operations. There is no shell, and subprocesses run as argv lists.
- It injects controlled **faults** into resources it owns. It then detects them, recovers, and verifies the recovery, timing each phase separately.
- It measures recovery in **benchmark campaigns**: 3 warm-ups and 30 trials, with raw CSV.
- It writes checksummed **evidence bundles**, each with an offline HTML report.

**Objectives.**
- *Academic:* cover the syllabus topics with executed and honestly labelled experiments (`docs/traceability/SYLLABUS_TRACEABILITY_MATRIX.md`).
- *Engineering:* safe execution, reproducible results, evidence integrity, and cleanup verification.

**Environments.**
- **A, native:** read-only host inspection, plus an owned 0700 workspace.
- **B, rootless Docker:** disposable labelled containers, and a Compose lab (web/PHP, MariaDB, DNS, SSH, client) on 127.0.0.1 only.
- **C, disposable VM:** not automated in 1.0.

**Scope of 1.0.** 36 of 60 planned experiments and 5 of 10 faults are VERIFIED. Case studies and guided demonstrations are never counted as verified.

**Architecture.** The run lifecycle is: YAML → strict Pydantic schema → registry → lifecycle → backends (native or Docker) → bounded executor → evidence. `docs/architecture.md` §0 describes the system as built. `docs/release/human_review/SECURITY_ARCHITECTURE.md` maps each control to its code.

## 2. Verify the exact source first

These values identify the preserved historical review archive, not the documentation maintenance tree. For the maintenance candidate use [the current validation record](../../history/pr1/README.md). Do not substitute a new ZIP under the historical filename or hash.


You receive a handover kit containing the ZIP, its `.sha256`, `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md`, `review_archive_manifest.txt` and `HANDOVER_SHA256SUMS`. The owner also tells you the archive SHA-256 through a second channel.

```bash
sha256sum LinuxForge_1.0.0_Independent_Review_Source.zip
```
Expected: `eca590ac0464c4f5dc6adb3d7e2bd8b194f51cf6d30abb65e1d299aac1a5e1b8`

```bash
unzip -z LinuxForge_1.0.0_Independent_Review_Source.zip
```
Expected: `46e7808d55b32814e848d6b9e9c6de3607e0b412`

```bash
unzip -q LinuxForge_1.0.0_Independent_Review_Source.zip -d review && cd review/LinuxForge-1.0.0 && git init -q && git add -A -f && git write-tree && rm -rf .git
```
Expected: `84bc84a65e7431ee79e7fe72f41a011ffc277ace`

If any of the three values differs, stop and tell the owner. A conclusion about any other source does not count.

**Which code was qualified.** The latest historical qualified implementation is `c0f1e99` (G7 r4). It differs from the archive commit only in documents (`docs/release/qualification/RELEASE_IDENTITY_VERIFICATION.md`). So a review of the archive is a review of the qualified code.

## 3. Install and run

Use a Linux x86_64 machine with CPython 3.12 or later, and run as an ordinary user, never as root. Create the virtual environment as `.venv` **inside** the extracted directory. With a venv anywhere else, the 27 ShellCheck tests skip.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e . --no-deps
```

```bash
.venv/bin/linuxforge doctor && .venv/bin/linuxforge run EXP-001
```
Expected: status PASS and a printed `evidence: <path>`.

```bash
.venv/bin/python -m pytest -q -m "not docker and not vm"
```
Expected: **1,158 passed, 1 skipped, 0 failed**. The skipped test needs a git checkout. This was checked on the release host by extracting the ZIP with `.venv` inside it.

**Optional:**
- `make test-docker` (37 tests) needs rootless Docker with a `rootless` context and `make lab-images`.
- `make test-browser` (26 tests) needs `playwright install chromium`, which is a download.

`REVIEWER_INSTRUCTIONS.md` §3 says what is safe to run.

## 4. Where the evidence is

| You want | Look at |
|---|---|
| The gate records you can re-run or compare | `docs/release/final/g7_verification_1.0.0_2026-12-09_r3.txt` (the G7 run on `a4366b7`: `make check` 1,196/1,196), `coverage_…_r3.txt`, `python_compat_…_r3.txt`, `quickstart_…_r3.txt` |
| Per-criterion results | `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv` (16 PASS, 4 CONDITION, 0 FAIL) |
| The defect history | `docs/traceability/DEFECT_CLOSURE_MATRIX.csv` (61 defects, all CLOSED) and `docs/release/human_review/HISTORICAL_SECURITY_FINDINGS.md` |
| Each control, its tests and how to reproduce it | `docs/release/human_review/SECURITY_CONTROLS_MATRIX.csv`, `SECURITY_TEST_EVIDENCE.md` |
| Evidence integrity | `.venv/bin/linuxforge verify-evidence docs/evidence/runs/<bundle>` on each of the 6 bundles. A modified copy must be rejected |

All of these records were written by the engineering agent. Treat them as claims to test, not as conclusions.

## 5. Re-inspect the five corrected findings

A separate **AI-assisted** review (not a human attestation) reported LF-REV-001..005. `docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md` gives the reproduction, root cause, fix commit and tests for each.

| ID | Inspect | Run |
|---|---|---|
| LF-REV-001 (High) | `src/linuxforge/core/executor.py`, `_feed_stdin` and the selector loop in `run()` | `pytest -q tests/regression/test_executor_stdin_deadline.py` |
| LF-REV-002 (High) | `src/linuxforge/core/assertions.py`, `_same_kind` and the four comparison operators | `pytest -q tests/regression/test_negative_checks_type_mismatch.py` |
| LF-REV-003 (Medium) | `src/linuxforge/core/workspace.py`, `rename_noreplace` and `Workspace.rename` | `pytest -q tests/regression/test_workspace_rename_noreplace.py` |
| LF-REV-005 (High) | `src/linuxforge/core/assertions.py`, `not_contains` type handling | `pytest -q tests/regression/test_negative_checks_type_mismatch.py` |
| LF-REV-004 (Low) | `docs/release/human_review/REVIEWER_INSTRUCTIONS.md` §1; `scripts/review_archive.sh --kit` | §2 of this guide |

**Questions to decide yourself:**
- Is each fix complete?
- Does each test fail on the old code? The fix commits are `15e9c6b`, `d1b077e`, `0228443` and `e6ca7e5`, if you have repository access.
- Did a fix introduce anything new?

## 6. Docker lab, browser pages and catalogue

**Lab.**

```bash
make lab-images
```

```bash
.venv/bin/linuxforge lab up
```

```bash
.venv/bin/linuxforge run EXP-035
```

```bash
.venv/bin/linuxforge fault FLT-01
```

```bash
.venv/bin/linuxforge lab down
```

Expected: PASS for the run and the fault, and `verified clean: True` from `lab down`. The 12 LAMP negative probes are in `SECURITY_TEST_EVIDENCE.md` §3.

**Browser pages.** These are an evidence report (`linuxforge report <bundle> -o report.html`) and an overview page (`linuxforge coverage --html overview.html`). They are static, have no scripts, and use the CSP `default-src 'none'`. Only Chromium was tested. Automated axe checks do not prove WCAG conformance, and no screen reader was used. Screenshots are in `docs/release/final/screenshots/`.

**Catalogue.** `linuxforge list` shows all 60 experiments with their states, and `linuxforge coverage` shows what is verified on your host. Definitions are in `experiments/`.

## 7. Known limitations (full list: `docs/release/qualification/FINAL_KNOWN_LIMITATIONS.md`, `docs/limitations.md`)

- Verified on one host only: Ubuntu 26.04 under WSL2, x86_64, rootless Docker 29.1.3. There is no claim for other distributions.
- Rootful Docker and the `docker` group are refused by design.
- Class C topics (SELinux, firewalld, LVM/RAID/LUKS, VM networking) are not automated.
- Workspace renames need `renameat2(RENAME_NOREPLACE)`. Process-group cleanup assumes an init process that reaps orphans.
- Evidence checksums prove integrity, not authorship. Dependencies are pinned by version, not by hash. No vulnerability scan has been run.
- Published main and cleanup PR #1 have successful hosted CI; see the current maintenance validation record. Local changes have no hosted CI until an authorized push.

## 8. Reporting a new defect

Record one row per finding in `docs/release/human_review/REVIEW_FINDINGS.csv`. It needs:
- the commit (`46e7808…`);
- severity, using the definitions in `REVIEWER_INSTRUCTIONS.md` §4;
- file and line;
- reproduction steps;
- expected versus observed behaviour;
- your evidence (command output, a file).

Send the CSV to the owner. Then:
1. The engineer reproduces each finding.
2. Confirmed findings are corrected with a regression test.
3. G7 is re-run on the new commit.
4. You receive the correction commit to re-inspect.

Whether a finding is closed is your decision.
