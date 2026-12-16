# Changelog

LinuxForge 1.0 is the fixed result of a seven-day campaign. The entries are grouped by campaign day. The source was published to GitHub after the final 1.0.0 qualification; no `v1.0.0` release tag has been created yet.

## 1.0.0 (unreleased; release approval pending)

### Repository and report redesign (2026-12-16)
No change to commands, experiments, evidence format or safety rules.
- Reports and the overview share one page layout with navigation, summary cards and a recovery flow (`docs/design-system.md`). The overview adds recent records and a chart of recorded downtimes, filters the catalogue by category, and now reports campaigns that fail verification instead of skipping them.
- A report inside a bundle says that its checksums were not checked there; `linuxforge report` verifies first and says so.
- Documentation reorganized by reader need, with new guides for installation, quick start, the CLI, experiments, faults, benchmarks, reports, troubleshooting and development. Root documents moved under `docs/`; old paths are mapped in `docs/history/README.md`.
- Added a code of conduct, issue forms and a pull request template.
- Security problems can be reported privately through GitHub. CI runs once for each pull request and on `main`.
- Corrected statements that hosted CI had never run.
- Reports and the overview no longer crash on checksum-valid records with a malformed recovery flag, mixed time zones or a metric name that is not text.
- Tests check internal links, named paths and the root directory. All sdist include patterns are anchored.

### Remediation of the separate AI-assisted A11/A18 review (2026-12-09)
These findings came from a separate AI-assisted review of the 1.0.0 archive (`ce6235a`). It is not a human attestation; A11 and A18 stay CONDITION. Closure: `docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md`.
- LF-REV-001 (High): the executor writes stdin non-blocking inside its deadline loop. A child that never reads its input can no longer stall a timeout, whatever the pipe size. Regression: `tests/regression/test_executor_stdin_deadline.py`.
- LF-REV-002 (High): a type mismatch now fails `not_equals` and `not_contains` instead of passing them. List membership uses the same int/float rule as `equals`. Regression: `tests/regression/test_negative_checks_type_mismatch.py`.
- LF-REV-003 (Medium): workspace renames are atomic no-replace (`renameat2`), with no replacing fallback. Regression: `tests/regression/test_workspace_rename_noreplace.py`.
- LF-REV-004 (Low): the review kit verifies the source from the ZIP alone. The post-archive records travel in a handover kit (`scripts/review_archive.sh --kit`).

### Final 1.0.0 qualification (2026-12-09)
- Version promoted from `1.0.0rc1` to `1.0.0` (local; no tag). Historical `1.0.0rc1` records are unchanged.
- FIN-DEF-001 (Medium): the representative evidence bundles' `stdout.log`/`stderr.log` were git-ignored, so a fresh clone could not verify them. They are now tracked; regression test `tests/regression/test_tracked_evidence_complete.py`.
- FIN-DEF-002 (Medium): a definition whose assertions were all optional could report PASS while its only check failed. The schema now requires at least one mandatory assertion; regression tests `tests/regression/test_status_needs_a_mandatory_check.py`.
- FIN-DEF-003 (Low): the `coverage --html` overview now redacts the user and host name from its evidence-root path, not only the home directory; regression test `tests/regression/test_overview_root_redacted.py`.
- SBOM regenerated: its LinuxForge version was stale (`1.0.0.dev1`).
- A16: `scripts/g7_verify.sh` now accepts the quick-start record that matches the current README and version (it used a fixed path); `scripts/quickstart_check.sh` records the installed version.
- Independent review packages for A11 (security) and A18 (code) in `docs/release/human_review/`; no review conclusion is pre-filled.

### Frontend redesign (2026-12-09, after G7)
- Run and campaign reports redesigned (`docs/design-system.md`): verdict first, failures first, recovery phase rail drawn to scale from `recovery.json`, per-trial benchmark chart from `trials.csv`, no horizontal overflow at 360 px. Same CSP, no script, autoescape unchanged.
- New output format: `linuxforge coverage --html FILE` writes a static, offline verification overview (catalogue with search and filters, recovery, benchmarks, last verified lab results). One inline script, allowed only by its SHA-256 hash.
- Historical evidence bundles are not rewritten; `linuxforge report BUNDLE -o FILE` renders the new view of any bundle.
- Values outside +/-1e15 (and NaN/inf) in records are shown as recorded but never drawn or computed with (a crash on such records was found by the new hostile tests).
- Tests: shared HTML audit (`tests/html_audit.py`), report semantics, overview end to end, and `make test-browser` (Playwright + axe-core; skips without Chromium). `scripts/frontend_contrast.py` measures the palette. Report: `docs/history/frontend/FRONTEND_REPORT.md`.

### Day 7 (2026-12-09)
- Version `1.0.0rc1`, the release candidate. Final `1.0.0` only on owner approval; no tag.
- `docs/release/release-notes.md`; SBOM (`docs/release/sbom.cdx.json`, `scripts/sbom.py`); release checksums (`docs/release/SHA256SUMS`); six representative evidence bundles (`docs/evidence/runs/`).
- README completed: architecture, catalogue, the verified benchmark chart (`scripts/benchmark_chart.py`), CI status, demo, academic context.
- `docs/architecture.md` section 0, as built (D7-DEF-001).
- `scripts/demo.sh` and the demo runbook; `scripts/quickstart_check.sh` (fresh-clone quick start); `scripts/g7_verify.sh` (A01-A20).
- Academic report, 14-slide presentation, and the U1 open-source case study (documented).
- D7-DEF-002 (Low): a refused `lab up` (lab already running) no longer claims the lab was "torn down again"; the running lab was never touched. Regression tests added (1103 tests).
- G7: A01-A20 evaluated on `97f8e59`: 16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL. Recommendation CONDITIONAL GO (`docs/release/qualification/RELEASE_ACCEPTANCE.md`).

### Day 6 (2026-12-09)
- `make ci`: runs the steps of the CI workflow locally (no Docker, no VM). The workflow itself has never run on GitHub.
- `scripts/g6_verify.sh`: test totals from JUnit, the defect register, wheel and sdist contents, and clean installs on CPython 3.12, 3.13 and 3.14.
- README rewritten (D6-DEF-001); `SECURITY.md`, `docs/limitations.md` and this changelog added to the sdist.
- `scripts/python_compat.sh` also copies `laboratories/` and links ShellCheck (D6-DEF-002).

### Days 1-5 retrospective hardening (2026-12-08 to 2026-12-09)
- **Security fixes:** 28 defects found by an internal adversarial audit (HRD-001..028), all closed with regression tests. See `docs/traceability/DEFECT_CLOSURE_MATRIX.csv` and `docs/history/development/SECURITY_ADVERSARIAL_TEST_REPORT.md`:
  - process-group cleanup and workspace file handling: `O_NOFOLLOW`/`O_NONBLOCK`, and stale workspaces whose ownership is unproven are left in place;
  - strict evidence JSON (duplicate keys, NaN, depth), agreement between the manifest and the record, and IPv6 and MAC redaction;
  - hostile-parameter rejection across every operation;
  - Bash lab scripts with awkward file names, and a restore validation bypass;
  - LAMP lab hardening;
  - CSV formula neutralisation and inert terminal output;
  - `ws_tar_extract` repaired (it could never succeed).
- **Gap closures:** CORE-004 (package discovery in `doctor`), SEC-017 (the SSH unauthorized-key control in EXP-033), and host interface, address and host-name inspection in EXP-019 (NET-001/002/007). None of these record identifying values.
- **Tests:** 369 new tests (733 collected at G5, 1102 after the audit), including recovery-engine adversarial cases, the evidence-verifier refusal paths, CLI paths, Docker-backend refusals and archive extraction. Coverage is reported in `docs/history/development/COVERAGE_IMPROVEMENT_REPORT.md`.
- **Supply chain:** `lab-base` Alpine packages pinned to exact versions (H-05).
- **Scripts:** `scripts/g1_verify.sh`; `scripts/coverage_summary.py`.

### Day 5 (2026-12-08)
- `linuxforge report`: an HTML report in every bundle (autoescape, strict CSP, no scripts).
- `linuxforge benchmark`: BENCH-01..06 and 08, with 3 warm-ups plus 30 measured trials, raw CSV and environment records.
- `linuxforge coverage`.
- EXP-053 (container isolation) and EXP-054 (enforced cgroup limits).
- Case studies and guides (DOCUMENTED / DEMONSTRATED; not counted as verified).

### Day 4 (2026-12-08)
- Recovery engine (REC-001..012) and fault catalogue: FLT-01, 02, 06, 07, 10.
- `linuxforge fault`; restart-safe lab images.

### Day 3 (2026-12-08)
- Rootless Compose lab (`linuxforge lab up|down|status`) bound to 127.0.0.1: DNS, SSH, Apache and LAMP over HTTPS with a local CA.
- EXP-028, 029, 033, 034, 035.

### Day 2 (2026-12-08)
- System, file, process and lab-container operations.
- SQLite run history and suites.
- 27 Bash lab scripts.
- Storage guard against physical devices.
- 26 experiment definitions.

### Day 1 (2026-12-08)
- Package, CLI, strict schema, closed operation registry, bounded executor and run lifecycle.
- Owned native workspace and rootless Docker backend.
- Atomic evidence bundles with SHA256SUMS, plus `verify-evidence`.
- EXP-001, EXP-002, EXP-009.
