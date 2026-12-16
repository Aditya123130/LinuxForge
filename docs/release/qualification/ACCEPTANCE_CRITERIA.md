# LinuxForge 1.0 — Acceptance Criteria

Every criterion is checked against evidence (command, exit code, output or file), never against an implementation
claim (MDP p.23). "Verified" always means: executed in a stated environment, result PASS, evidence bundle present and
`verify-evidence` passing.

## 1. Status definitions
| Status | Meaning | Counts toward "verified" metrics? |
|---|---|---|
| IMPLEMENTED | Code/definition exists; not yet executed successfully with evidence | No |
| VERIFIED | Executed, PASS, evidence bundle with valid `SHA256SUMS` | **Yes** |
| DEMONSTRATED | Guided manual procedure performed with captured commands/output | No |
| DOCUMENTED | Case study or guide written | No |
| BLOCKED | Capability or approval missing; reason recorded | No |
| NOT COVERED | Deliberately out of scope; reason recorded | No |

## 2. Deliverable tiers (MDP p.3, priorities in `docs/traceability/REQUIREMENTS_MATRIX.md`)
| Metric | Minimum = release requirement | Target | Stretch | Counted from |
|---|---|---|---|---|
| Verified experiments | 30 | 45 | 60 | `linuxforge coverage` over evidence bundles |
| Bash scripts | 15 | 25 | 25 | scripts passing `bash -n`, ShellCheck and their tests |
| Verified fault scenarios | 5 (FLT-01, 02, 06, 07, 10) | 8 | 10 | recovery evidence meeting REC-001…012 |
| Meaningful automated tests | 70 | 120 | 150+ | `pytest` collected/passed report |
| Benchmark campaigns | 3 (BENCH-01, 03, 06) | 5 | 8 | raw trial CSVs (3 warm-ups + 30 trials) |
| Tested backends | 2 (native, docker) | 2 | 3 (+vm) | integration test runs per backend |
| Syllabus units mapped | 6 | 6 | 6 | traceability CSV |
| Practical categories mapped | 13 | 13 | 13 | traceability CSV |

A **meaningful test** asserts observable behaviour of LinuxForge code or scripts and would fail if that behaviour
broke. Parametrised cases count individually only when they exercise distinct behaviour (e.g. different rejection
reasons). Import-only, tautological or skipped tests do not count.

## 3. Daily completion gates (MDP p.19, made measurable)
| Gate | Pass condition (all required) |
|---|---|
| G1 | (1) `pip install -e .` into a fresh venv exits 0; (2) `linuxforge --version` and `--help` exit 0; (3) `linuxforge list` lists ≥3 valid definitions; (4) `linuxforge run EXP-001` exits 0 with status PASS; (5) the evidence directory contains the MDP p.10 files and `linuxforge verify-evidence <dir>` exits 0; (6) tampering one evidence byte makes `verify-evidence` fail (test); (7) unknown op, unknown YAML field, path traversal and `shell`-string inputs are rejected (tests); (8) `pytest` ≥25 passing, 0 failing |
| G2 | All class A/B system and Bash experiments in scope PASS; ≥15 scripts pass `bash -n` + ShellCheck + tests; physical-device storage targets rejected (test); history and suites work |
| G3 | `linuxforge lab up` succeeds twice from clean state; EXP-033, 034, 035 VERIFIED (HTTPS body + certificate verified against lab CA + DB query); no lab port bound outside 127.0.0.1 (test); `lab down` leaves no labelled resource |
| G4 | ≥5 fault scenarios VERIFIED with separated confirmation/detection/restoration/cleanup timings; failed recovery → FAIL and failed cleanup → FAIL (tests); interrupted run cleaned up (test) |
| G5 | Feature freeze entry in tracker; ≥3 benchmark campaigns with raw data; HTML report renders with escaped content (test); traceability regenerated with real statuses |
| G6 | 0 open critical/high safety defects; ≥70 meaningful tests passing; clean install re-run; CI workflow passes locally (`make ci`) and on GitHub only if push approved |
| G7 | A01–A20 evaluated below; decision recorded with evidence |

## 4. Release acceptance gates (MDP p.20)
A01–A18 are release blockers; A19–A20 are academic deliverables.

| Gate | Condition | Verification method |
|---|---|---|
| A01 | Clean package installation | Build wheel + sdist; install wheel into a fresh venv on 3.12 and 3.14; `linuxforge --version` |
| A02 | CLI functionality | CLI test suite for all 18 commands + exit codes |
| A03 | Schema enforcement | Negative tests: unknown fields, unknown ops, bad types, malformed YAML, unsafe YAML tags |
| A04 | Reproducible default Docker lab | `lab down && lab up` from clean state twice; same services healthy |
| A05 | ≥30 verified experiments and ≥15 scripts | `linuxforge coverage` + evidence bundles; script test report |
| A06 | ≥5 verified fault/recovery scenarios | Evidence with REC-001…012 fields populated |
| A07 | Safe command execution | Tests: no `shell=True`, argv only, timeouts, output caps, command interpolation impossible |
| A08 | Resource limit enforcement | Container memory/CPU/pids limits observed (e.g. OOM kill of bounded load recorded) |
| A09 | Cleanup verification | After every suite: no labelled containers/networks/volumes, no workspace residue (test) |
| A10 | No unresolved critical defects | Defect list in tracker |
| A11 | No known high-severity safety defects | Codex security review report |
| A12 | Evidence integrity | `verify-evidence` passes on all release evidence; tamper test fails as expected |
| A13 | ≥3 real benchmark campaigns | Raw CSVs, environment record, summary statistics |
| A14 | Complete syllabus mapping, honest statuses | `build_matrices.py --check`; every row has a status; DEMO/CASE never counted as verified |
| A15 | CI results and limitations | GitHub Actions run (if push approved) or explicit "CI not executed on GitHub" limitation |
| A16 | README quick-start verified | Fresh clone/venv re-run of the quick start, transcript kept |
| A17 | License and dependency compliance | Apache-2.0 LICENSE; dependency licenses listed; no incompatible license |
| A18 | Separate review pass | Codex review reports for G3/G6/G7 with dispositions |
| A19 | Academic report | ~25–30 pages, prescribed sections, real outputs (MDP p.21) |
| A20 | Live demo rehearsal | 5–8 min rehearsal record (MDP p.21) |

**Decision rule (MDP p.20):** GO = A01–A18 pass. CONDITIONAL GO = only accepted non-critical limitations within the
declared scope. NO-GO = unresolved safety, functionality or reproducibility blocker → deliver a clearly labelled
incomplete educational snapshot.

## 5. Phase 0 acceptance (this gate)
| Criterion | Evidence |
|---|---|
| Both PDFs read completely and preserved | `docs/history/phase0/pdf_checksums.sha256` (verified OK 2026-12-08) |
| 15 Phase 0 documents exist | `docs/history/development/PHASE_0_FINAL_REPORT.md` §1 inventory |
| Machine-readable requirements and traceability, counts validated | `build_matrices.py --check` exit 0 |
| Environment assessed read-only, with corrected SELinux detection | `docs/history/development/ENVIRONMENT_READINESS.md`, probe evidence, regression test |
| No host modification by the agent; nothing pushed | `docs/history/development/PHASE_0_FINAL_REPORT.md` §7 |
