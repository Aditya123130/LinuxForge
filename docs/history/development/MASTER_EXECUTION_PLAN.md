# LinuxForge 1.0 — Master Execution Plan

Source: MDP section 14 (p.19) refined with Phase 0 evidence. Day numbers are relative to Phase 0 approval; Day 1
starts only after the owner approves the Phase 0 gate. Tentative calendar if approved on 2026-12-08: Day 1 =
2026-12-09 … Day 7 = 2026-12-15.

## 1. Document mapping (MDP p.22 deliverables ↔ Phase 0 deliverables)
No duplicates were created; equivalent documents carry the Phase 0 names.

| Master plan requires | Provided by | Notes |
|---|---|---|
| `REQUIREMENTS.md` | `REQUIREMENTS_MATRIX.md` + `REQUIREMENTS_MATRIX.csv` | 409 requirements, generated |
| `TRACEABILITY.csv` | `SYLLABUS_TRACEABILITY_MATRIX.csv` + `.md` | 190 syllabus rows, generated |
| `IMPLEMENTATION_PLAN.md` | this file + `docs/history/development/DAY_01_EXECUTION_PLAN.md` | Day 2–7 plans are written at each preceding gate |
| `SAFETY_BOUNDARIES.md` | `SAFETY_BOUNDARIES.md` | Same name |
| Gate ledger | `PROGRESS_TRACKER.md` | Daily gate reports appended there |
| `ARCHITECTURE.md` (repo file, p.14) | `ARCHITECTURE.md` | Same file serves Phase 0 review and release |
| `SECURITY.md`, `LIMITATIONS.md` (p.14) | Written Day 6, derived from `SAFETY_BOUNDARIES.md` and gate results | Not duplicated now |
| `CONTRIBUTING.md` (p.14) | `CONTRIBUTING.md` | Holds the version-control strategy |
| Phase 0-only | `PROJECT_CHARTER.md`, `ENVIRONMENT_READINESS.md`, `RISK_REGISTER.md`, `ACCEPTANCE_CRITERIA.md`, `TEST_STRATEGY.md`, `PHASE_0_FINAL_REPORT.md` | No MDP equivalent; additive |

## 2. Seven-day schedule
Each day: ~1 h planning/gate prep, implementation blocks, ≥1 h verification, gate report in `PROGRESS_TRACKER.md`.

| Day | Work package (MDP p.19 + Phase 0 refinements) | Requirements | Gate (MDP) and measurable check |
|---|---|---|---|
| 1 | Git baseline; `pyproject.toml`, package skeleton, CLI (`--help`, `--version`, `doctor`, `list`, `inspect`, `run`, `--dry-run`, `verify-evidence`, `cleanup`); schema + registry; safe executor; lifecycle; capability detection; native backend + owned workspace; evidence writer; EXP-001, EXP-002, EXP-009 definitions; Docker backend scaffold (detects access; BLOCKED if denied); unit + negative tests | CORE-001…014,017–020; EVD-001…007,012–014; CLI-01…05,07,10,16,17,19,20; NEG-01,02,03,09; PKG-01,09,11 | **G1**: clean venv install; `linuxforge list` shows definitions; `linuxforge run EXP-001` exits 0 with PASS; `linuxforge verify-evidence` on that run exits 0; ≥25 tests pass. Detail: `docs/history/development/DAY_01_EXECUTION_PLAN.md` |
| 2 | System, files, users (container), permissions, ACL, process, memory, devices; history + suites; Bash scripts SCR-01…12, 18, 19, 23 (+ others if time); storage guard (physical devices rejected); VM storage guide draft | SYS-*, FS-001…011,020,021; SCR-*; CORE-015/016; NEG-06; EXP-003…020, 043…046, 058…060 | **G2**: all class A/B system and Bash tests pass; ≥15 scripts pass `bash -n` + ShellCheck + tests; a storage operation naming `/dev/sd*`, `/dev/nvme*` or `/mnt/c` is rejected by a test |
| 3 | `lab up/down`; isolated lab network (collision-checked); DNS, SSH, Apache, LAMP + HTTPS with local CA, Experiment Registry app; Samba/FTP/TFTP/Squid/SMTP/TELNET profiles as time allows; DHCP/NFS guides | NET-*, SVC-*, EXP-028, 029, 033…042 | **G3**: `lab up` deploys the default lab twice from clean state; EXP-034, EXP-035 (HTTPS body + verified certificate + DB query) and EXP-033 PASS; lab ports bound to 127.0.0.1 only (test) |
| 4 | Fault + recovery engines; FLT-01, 02, 06, 07, 10 (mandatory), then 03–05; resource limits; cleanup verification; SELinux/Firewalld in VM if KVM approved, else guided | FLT-*, REC-*, SEC-*, TST-09/10, EXP-049…052 | **G4**: five fault scenarios VERIFIED with REC-001…012 evidence; a forced recovery failure yields FAIL (test); an interrupted run cleans up (test) |
| 5 | Docker resource tests; VM/Kubernetes guides; IoT/cloud case studies; benchmarks (BENCH-01, 03, 06 minimum); HTML report viewer; `coverage` command; traceability update. **Feature freeze at end of day** | ADV-*, BENCH-*, BM-*, EVD-008…011,015, CLI-11…15, EXP-053…057 | **G5**: freeze recorded; ≥3 benchmark campaigns with 3 warm-ups + 30 trials raw CSV; scope and exclusions recorded in tracker |
| 6 | Integration, negative, security, regression tests; clean installation; CI workflow; defect fixing; `SECURITY.md`, `LIMITATIONS.md`, `CHANGELOG.md` | TST-*, NEG-*, PKG-*, SAFE-* | **G6**: no open critical/high safety defect; test totals reported as collected/passed/failed/skipped; ≥70 meaningful tests |
| 7 | Independent review (Codex), wheel + sdist, evidence audit, README quick start re-run, academic report, slides, demo rehearsal, release decision | ACC-A01…A20, REL-* | **G7**: A01–A18 evaluated with evidence → GO / CONDITIONAL GO / NO-GO. Publication only with separate approval |

## 3. Critical path and dependencies
```
Day1 core+native ──► Day2 system/Bash ──► Day4 FLT-02/06/07 (native) ─┐
        │                                                              ├─► G4 (5 faults) ─► Day5 bench ─► G6 ─► G7
        └─ Docker access (approval) ─► Day3 lab ─► Day4 FLT-01/10 ─────┘
KVM fix + Rocky image (approval) ─► class C experiments (target/stretch only; off the critical path)
```
- **Docker access must be resolved before the end of Day 2.** Without it: G3 fails, FLT-01/10 cannot be verified, A04/A05/A06 are at risk.
- The minimum release set (32 experiments, 15 scripts, 3 benchmarks) needs no VM.

## 4. Descope ladder (apply in order; never cut safety or verification)
1. Stretch experiments (VM-only STR items), FLT-08/09, BENCH-02/07/08, SBOM.
2. Target services: TELNET, Squid/SMTP, TFTP → guided demonstrations.
3. Target experiments needing the VM → DEMONSTRATED (guided) instead of VERIFIED.
4. HTML viewer polish (keep escaping and core pages).
5. Target scripts beyond the 15 minimum.
Never cut: safety tests, cleanup verification, evidence integrity, honest statuses, minimum metrics.

## 5. Daily control (MDP p.19)
At each gate append to `PROGRESS_TRACKER.md`:
```
### Gate Gn — <date> — PASS | FAIL | PARTIAL
Implemented scope: …
Commands executed (with exit codes): …
Real results (tests collected/passed/failed/skipped; experiments VERIFIED): …
Known defects (ID, severity): …
Blockers / approvals needed: …
Traceability updated: yes/no (build_matrices.py --check)
Next priorities: …
```
A gate that fails is reported as failed; the next day starts by fixing it before new scope.

## 6. Agent coordination
Claude Code implements; Codex reviews at G3 (architecture + safety), G6 (security + regression) and G7 (release
readiness). Review findings are filed under `reviews/<gate>-<topic>.md`; Claude applies fixes. No concurrent edits to
the same file (`CONTRIBUTING.md`).
