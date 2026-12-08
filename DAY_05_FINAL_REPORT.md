# LinuxForge 1.0 — Day 5 Final Report (gate G5)

Date: 2026-12-08 · Branch: `day5/bench` · Gate record: `docs/day5/g5_verification_2026-12-08.txt` (an earlier full PASS run on `759b683`, before the review fixes, is kept as `docs/day5/g5_verification_2026-12-08_pre_review_759b683.txt`).

All review statements in this report come from a separate **internal self-review pass** by Claude Code, the sole engineering agent (owner decision A10). They are not an independent or external review.

## 1. Executive summary

**G5 gate checks: PASS (pre-audit).** Every G5 condition from `ACCEPTANCE_CRITERIA.md` holds. `scripts/g5_verify.sh` re-executed them on the clean commit `948811c` (after the review fixes) and exited 0 (16 checks, all PASS). The owner's hardening instruction of 2026-12-08 requires a Days 1-5 retrospective audit before the **final** G5 decision, the feature freeze and integration; that decision is recorded in `POST_AUDIT_GATES.md`, and this report is preserved as the pre-audit record.

| G5 condition | Result | Proof |
|---|---|---|
| Feature-freeze entry in the tracker (scope in and out) | Recorded | `PROGRESS_TRACKER.md` "Feature freeze (G5)" |
| ≥3 benchmark campaigns with raw data | **7** qualifying campaigns (BENCH-01…06, 08), each 3 warm-ups + 30 measured trials, all PASS, every trial kept in `trials.csv`. The minimum three (BENCH-01, 03, 06) were run again on the gate commit, also qualifying | `docs/day5/benchmarks/` (tracked copies, integrity verified by the gate, §3); gate record §3–§4 |
| HTML report renders with escaped content (test) | `report.html` in every new bundle and campaign, covered by `SHA256SUMS`. Jinja2 autoescape, CSP `default-src 'none'`, no script and no external resource. Hostile strings in YAML, logs and assertions only ever appear escaped | `tests/security/test_report_escaping.py` (9 tests, HTML parser audit of every tag and attribute); gate record §6 |
| Traceability regenerated with real statuses | Generator updated with Day 5 statuses; `--check` OK | §7 below |

**Not done and not claimed:**

- **BENCH-07** (network detection) needs FLT-08/09, which are not implemented. `linuxforge benchmark --list` shows it as planned.
- **EXP-055/056/057** (class C VM or cluster work) are not implemented. KVM/QEMU and Kubernetes exist as a guided demonstration (ADV-02, DEMONSTRATED) and a document (ADV-05, DOCUMENTED). No Kubernetes cluster was installed or run.
- The case studies (ADV-03, 06…12) are **DOCUMENTED** only. They never count as verified.
- FLT-03/04/05/08/09, EXP-037…042 and destructive storage (EXP-021…026) were not done.
- Nothing was pushed, tagged or published. Hosted CI has **not run**.

## 2. What was built

| Area | Files | Notes |
|---|---|---|
| HTML report (EVD-011/015) | `evidence/report.py` | Jinja2 3.1.6 (ADR-01; now a declared dependency, already in `.venv`, nothing new installed), `autoescape=True`, `StrictUndefined`, templates in code. CSP meta `default-src 'none'; style-src 'unsafe-inline'; img-src 'none'; base-uri 'none'; form-action 'none'`. Unknown statuses are coerced to ERROR, so they cannot inject a CSS class. Logs are truncated for display at 64 KiB (the bundle keeps the full log) |
| Bundles | `core/lifecycle.py`, `evidence/writer.py`, `evidence/verify.py` | The runner adds `report.html` before writing the bundle. `manifest.missing` lists `report.html` only when it is absent (older bundles still verify). `write_bundle(kind="campaign")`. `verify` handles campaign directories (status, campaign ID = manifest run ID, kind consistent with the files). `VerifyReport.contents` holds only hash-verified bytes, and those are the only bytes the renderer ever sees |
| CLI-14 | `linuxforge report PATH [--format html\|json] [-o FILE]` | Verifies first and refuses an invalid bundle (exit 1). Never overwrites, never writes into the bundle |
| Benchmark engine (BM-01…10, EVD-008) | `benchmarking/campaign.py` | Fixed, code-defined campaigns (no YAML). Warm-ups are recorded but excluded from the summary. Timing uses `monotonic_ns`. Summary: median/min/max/P95 by nearest rank; P99 is refused below 100 observations. Recovery phases are recorded separately; downtime = detection + restoration, with the poll-interval resolution stated. `getrusage` CPU and `ru_maxrss` are reported with their caveats. The environment record carries no identity. A BLOCKED first trial stops the campaign; an interrupt gives ERROR; any failed measured trial gives FAIL; "qualifying" needs PASS with ≥3 warm-ups and ≥30 trials |
| CLI-12 | `linuxforge benchmark BENCH-ID \| --list [--repeat --warmups --evidence-dir --json]` | Exit code follows the campaign status |
| CLI-15 | `linuxforge coverage [--syllabus] [--json]`, `evidence/coverage.py` | Planned vs implemented vs verified *here*: an intact, non-stale PASS bundle in this evidence root, recorded with the current definition and tool version. Syllabus IDs are reported as "referenced", never as "covered" |
| Virtualization ops | `operations/virtualization.py` (5): `ctr_cgroup_limits`, `ctr_pids_probe`, `ctr_pids_reap`, `ctr_memory_probe`, `ctr_isolation` | They run only inside this run's labelled lab container (128 MiB, no swap, 128 pids, 1 CPU, no network). The argv is fixed in code, and YAML picks only bounded numbers. The closed registry has 98 operations |
| Experiments | `experiments/virtualization/EXP-053.yaml`, `EXP-054.yaml`; suite `virtualization` | EXP-053: deployment and isolation (16 assertions). EXP-054: limits read back and enforced (10 assertions) |
| Documents | `docs/case_studies/` (README + 10 documents) | VirtualBox/Xen and hypervisor types, Contiki, RIOT, FreeRTOS, TinyOS, public cloud, OpenStack, serverless/multi-tenancy (DOCUMENTED). KVM/QEMU guide with recorded host evidence (DEMONSTRATED). Kubernetes guide (DOCUMENTED). The plan named `docs/guides/` for the two guides; they were kept with the case studies so there is one index |
| Gate script | `scripts/g5_verify.sh` | Isolated state; tracked campaign integrity; fresh minimum campaigns; virtualization suite; report safety; coverage; wheel install; residue check |

## 3. Benchmark results (this WSL2 host only, BM-10; no extrapolation)

All campaigns: 3 warm-ups + 30 measured trials, 0 failed trials, PASS, qualifying. Raw data: `docs/day5/benchmarks/<campaign-id>/trials.csv`.

| Campaign | Target | ID | Headline (median / P95, ms) |
|---|---|---|---|
| BENCH-01 Execution overhead | EXP-001 | `20261208T122721Z-92b1bd71` | overhead 67.7 / 92.5 |
| BENCH-02 Permission restoration | FLT-06 | `20261208T122734Z-741653a6` | downtime 0.2 / 0.4 |
| BENCH-03 Process recovery | FLT-02 | `20261208T122724Z-af9545b3` | downtime 51.6 / 52.4 |
| BENCH-04 Apache recovery | FLT-01 (default lab) | `20261208T122918Z-2cda4439` | downtime 2170.65 / 2363.8 |
| BENCH-05 Container recovery | FLT-10 | `20261208T122739Z-8dadae67` | downtime 506.6 / 748.4 |
| BENCH-06 File restoration | FLT-07 | `20261208T122730Z-17df5f37` | downtime 12.6 / 15.3 (one cleanup outlier of 509.8 ms, kept) |
| BENCH-08 Report generation | EXP-001 bundle | `20261208T122738Z-0b5b7319` | verify + render 1.14 / 1.34 |

Re-runs on the gate commit `948811c`: BENCH-01 `20261208T125625Z-d46ccb0d` (overhead 67.5 / 71.4), BENCH-03 `20261208T125628Z-4dee6613` (downtime 52.4 / 52.8), BENCH-06 `20261208T125635Z-b71a57d9` (downtime 12.35 / 13.6); all qualifying PASS, consistent with the tracked campaigns.

How to read these numbers:

- Downtime is an *observed* interval. Its resolution is bounded by the probe poll interval, which `campaign.json` records as `downtime_resolution_seconds`.
- BENCH-04 is dominated by the deliberate settle-and-re-check after the web service restarts (D4-DEF-001).
- BENCH-01 "overhead" includes evidence writing with fsync and the HTML rendering. It is not a comparison with any other tool.

## 4. Experiments added (gate suite run `20261208T125641Z-a88e9953`)

| ID | Result | Observed |
|---|---|---|
| EXP-053 Docker deployment and isolation | PASS 16/16, bundle `20261208T125641Z-3305ba8d` verified | 7 namespaces (pid, net, mnt, uts, ipc, cgroup, user) differ from this process; only `lo`; PID 1 is the container's init; effective capabilities below the host bounding set; hostname differs |
| EXP-054 Enforced Docker limits | PASS 10/10, bundle `20261208T125644Z-ba365f8f` verified | Read back: memory.max 128 MiB, swap 0, pids.max 128, CPU quota = period. Enforced: forks refused under pids.max (125 started in the development run); a 256 MiB allocation OOM-killed with exit 137; the container survives; pids released afterwards |

## 5. Tests and quality gates (executed locally, 2026-12-08)

| Gate | Result |
|---|---|
| `make check` on the gate commit | exit 0. **733 collected / 733 passed / 0 failed / 0 skipped**. Coverage 88% |
| Cases per marker (some cases carry more than one marker) | unit 348, integration 218, security 187, docker 37, cli 47, regression 9, recovery 18 |
| Report safety | 9 tests: every untrusted field escaped, unknown status, corrupt records, large logs, campaign report, checksummed `report.html`, CLI refusals, tampered bundle refused, D5-DEF-002 |
| Benchmark method | 16 tests: nearest-rank percentiles, P99 refusal, warm-ups excluded, failed trials kept, BLOCKED first trial, interrupts (inside a run, outside a run, SIGTERM), short campaign never qualifying, campaign tampering, environment without identity, bounds, real file-restoration and report campaigns, CLI |
| Docker tests | Run against the real rootless daemon (incl. EXP-053/054), not skipped |
| Wheel | Built and installed in a clean venv outside the repository: `run`, `report` and `benchmark` work |
| Hosted CI | **NOT RUN** (push not authorized) |

## 6. Safety

- **Report.** It is a static file: no script, no external resource, CSP `default-src 'none'`. Every value comes from the bundle's own hash-verified records and is escaped. `linuxforge report` renders only a bundle that verifies.
- **Limits probes.** Fork and memory probes stay inside the run's own container cgroup, which is the boundary being demonstrated. The container is checked afterwards. A mandatory cleanup step (`ctr_pids_reap`, exact command line `sleep 3`, never the container's main process) makes sure no probe child is left behind, and the container is removed by the normal run cleanup.
- **Host side.** It is read-only: `/proc/self/ns/*` and `/proc/self/status` are read only for the comparison, and the host name itself is never recorded (only a boolean).
- **Environment records.** Benchmark environment records contain OS, kernel, CPU model, memory, versions and commit, but no host name, user name or address (test).
- **Docker.** Rootless context only; no sudo, no prune, no host network/firewall/account/storage change; no privileged container, socket mount or host namespace.

## 7. Defects (found by the internal review pass or by honest results, all fixed)

| ID | Severity | Defect | Fix | Regression test |
|---|---|---|---|---|
| D5-DEF-001 | Low (integrity of the record) | A Ctrl-C between two trials, or at any time during the BENCH-08 verify/render loop, was outside every run's signal guard. It escaped as a traceback and no campaign record was written. SIGTERM there ended the process the same way | The campaign loop turns SIGTERM into an interrupt while it runs (handler restored afterwards). An interrupt outside a run stops the campaign as ERROR, which is still written and verifiable | `tests/unit/test_benchmark.py::test_d5_def_001_interrupt_outside_a_run_still_writes_the_campaign`, `::test_d5_def_001_sigterm_between_runs_is_an_interrupt_and_the_handler_is_restored` |
| D5-DEF-002 | Low | `linuxforge report -o` into a missing directory crashed with a traceback | Clean error, exit 3 (ERROR), nothing created | `tests/security/test_report_escaping.py::test_d5_def_002_report_into_a_missing_directory_is_a_clean_error` |
| D5-DEF-003 | Medium (found by an honest ERROR during development, before commit) | The first EXP-054 run reported ERROR. busybox `sh` aborts the whole script at the first refused fork, so the result line was never printed. The leftover long sleeps kept the cgroup full, so even `docker exec` failed (exit 128) and cleanup could not run | One "+" line per successful fork (counted, no final line needed); short `sleep 3`; bounded `_retry_exec` while the cgroup is full; a mandatory `ctr_pids_reap` cleanup step | `tests/docker/test_virtualization.py` (EXP-054 PASS with cleanup verified) |

**Other review notes (no change needed):**

- The report renderer receives only bytes whose SHA-256 matched. Every file is still checked, so all problems are reported.
- `ctr_isolation` compares the container hostname with this host's name, but it records only the boolean, never the name.
- `ctr_memory_probe` requires both a new `oom_kill` event and exit 137 before it reports an OOM kill. Either one alone is not enough.
- BENCH-01 numbers include the Day 5 HTML rendering in every run (about 1 ms, see BENCH-08).

## 8. Requirements status (generator; `--check` OK)

- **Requirements:** 230 VERIFIED, 20 IN_PROGRESS, 6 IMPLEMENTED, 11 DONE, 9 DOCUMENTED, 1 DEMONSTRATED, 6 BLOCKED, 126 NOT_STARTED (409 total).
- **Syllabus trace:** 62 VERIFIED, 10 IN_PROGRESS, 33 DOCUMENTED, 2 DEMONSTRATED, 83 NOT_STARTED (190 rows).
  - DOCUMENTED and DEMONSTRATED rows are case studies or guided material, never verified.
  - CP-02 (installation) stays NOT_STARTED.
- **Newly VERIFIED:**
  - BENCH-01…06, 08;
  - BM-01…10;
  - EVD-008/010/011/015 (SUB-S12 complete);
  - CLI-12/14/15;
  - EXP-053/054;
  - ADV-01, ADV-04;
  - TST-01/02/03/06 counts;
  - GATE-G5 stays IN_PROGRESS until the post-audit decision.
- **Other statuses:**
  - ADV-02 DEMONSTRATED;
  - ADV-03/05…12 DOCUMENTED;
  - SUB-S10 and SUB-S11 IN_PROGRESS (EXP-055/056/057 and BENCH-07 missing).

## 9. Release-target tracking (verified only)

| Metric | Now | MIN / TGT / STR |
|---|---|---|
| Experiments verified | **36** (FLT scenarios are counted separately) | 30 / 45 / 60 |
| Bash scripts verified | 25 | 15 / 25 / 25 |
| Fault scenarios verified | 5 (FLT-01, 02, 06, 07, 10) | 5 / 8 / 10 |
| Tests passing | 733 | 70 / 120 / 150+ |
| Benchmarks | **7** qualifying campaigns (BENCH-01…06, 08) | 3 / 5 / 8 |
| Backends in use | 2 (native, rootless Docker); VM qualified for boot only | 2 / 2 / 3 |

## 10. Decision and handover

**G5 gate checks PASS (pre-audit).** The feature freeze is provisional. Integration into `main` is deferred until the Days 1-5 retrospective audit and the G1-G5 requalification (`POST_AUDIT_GATES.md`).

**Next: the Days 1-5 retrospective audit, then Day 6 (`MASTER_EXECUTION_PLAN.md`, G6): hardening and documents.**

- 0 open critical or high safety defects, confirmed by a fresh internal review pass over the whole code base.
- ≥70 meaningful tests passing.
- A clean install re-run.
- `make ci` passing locally (hosted CI only if push is approved).
- `SECURITY.md` and `LIMITATIONS.md`, derived from `SAFETY_BOUNDARIES.md` and the gate results.
- User documentation.

Under the freeze, Day 6 does not add features. It allows fixes, tests and documents only.

**Carried items:**

- EXP-021…026 need the owner's storage authorization;
- SEC-004 needs a guided su-to-root demonstration;
- CORE-004 needs re-evaluation;
- U4-15 package install/remove;
- BENCH-07, FLT-03/04/05/08/09, EXP-037…042 and EXP-055…057 are out of scope by the freeze.
