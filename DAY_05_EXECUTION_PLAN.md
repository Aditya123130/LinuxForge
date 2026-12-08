# LinuxForge 1.0 — Day 5 Execution Plan (gate G5)

Date: 2026-12-08 · Branch: `day5/bench` (from `main` at `7f59d2f`, G4 integrated) · Engineer: Claude Code (sole agent, A10).

Source: `MASTER_EXECUTION_PLAN.md` Day 5 row; `ACCEPTANCE_CRITERIA.md` G5; `TEST_STRATEGY.md` §5 (BM-01…10); ADR-01 (Jinja2 autoescape) and ADR-09 (bundle incl. `report.html`).

**G5:** the feature freeze is recorded in the tracker; at least 3 benchmark campaigns ran with 3 warm-ups + 30 trials and raw CSV; the HTML report renders with escaped content (test); traceability is regenerated with real statuses; scope and exclusions are recorded in the tracker.

## 1. Work packages (in order)

| # | Package | Requirements | Done when |
|---|---|---|---|
| 1 | **HTML report.** `evidence/report.py` renders a static, offline `report.html` (Jinja2 `autoescape=True`, inline CSS, CSP `default-src 'none'`, no script, no external resource) from the bundle's own records. The writer includes it in every new bundle, so it is covered by `SHA256SUMS`. Older bundles keep their explicit "missing" record and still verify. CLI `linuxforge report PATH [--format html\|json] [--output FILE]` renders a run bundle or a benchmark campaign (verified first) | EVD-011, EVD-015, CLI-14 | Hostile strings (`<script>`, quotes, `javascript:`) in YAML/stdout/assertions appear only escaped (test); the report contains no `<script` and no `http(s)://` resource; bundle verify OK |
| 2 | **Benchmark engine.** `benchmarking/campaign.py`: a fixed, code-defined set of campaigns (no YAML). 3 warm-ups (logged, excluded) + N measured trials (default 30). Monotonic ns timing. Every trial is kept, including failures. CPU (`getrusage` self + children delta) and peak RSS (`ru_maxrss`) with the method stated. Summary is median/min/max/P95 (nearest rank), never P99. Recovery campaigns record confirmation/detection/restoration/cleanup separately, and downtime is stated as bounded by the probe poll interval. The campaign directory holds `campaign.json` (BM-01 environment + commit + method), `trials.csv` (raw), `summary.csv`, `report.html`, the trial bundles, and `SHA256SUMS`. `verify-evidence` accepts a campaign directory | BENCH-01/02/03/04/05/06/08, BM-01…10, EVD-008, CLI-12 | Unit tests for statistics, CSV, failure retention and the P99 refusal; CLI tests |
| 3 | **Campaigns executed.** BENCH-01 (execution overhead, EXP-001), BENCH-03 (process recovery, FLT-02) and BENCH-06 (file restoration, FLT-07) as the minimum; then BENCH-02 (permission restoration, FLT-06), BENCH-05 (container recovery, FLT-10), BENCH-04 (Apache recovery, FLT-01, lab up) and BENCH-08 (report generation) | BENCH-* | Raw CSV with 30 measured rows each; results are stated for this WSL2 host only (BM-10) |
| 4 | **`linuxforge coverage`.** Planned vs implemented vs verified-on-this-host (an intact, non-stale PASS bundle) per experiment, fault scenario and syllabus ID mapped by definitions | CLI-15 | CLI tests; never reports verified without an intact bundle |
| 5 | **Case studies and guides (DOCUMENTED, never VERIFIED).** `docs/case_studies/`: VirtualBox/Xen and hypervisor types, Contiki, RIOT, FreeRTOS, TinyOS, AWS/Azure/GCP, OpenStack, serverless/multi-tenancy; `docs/guides/`: KVM/QEMU and Kubernetes guided demonstrations | ADV-03, 05…12 | Documents reviewed; status DOCUMENTED/DEMONSTRATED only |
| 6 | *(if time allows)* **EXP-054 Docker resource limits** and **EXP-053 Docker deployment** in the run container (the cgroup limits read back and enforced: pids refused, memory limit visible) | EXP-053/054, ADV-04 | PASS with verified evidence |
| 7 | **Freeze and gate.** Feature-freeze entry (scope in and out) in the tracker; matrices regenerated; `scripts/g5_verify.sh` on a clean commit; `DAY_05_FINAL_REPORT.md`; integrate | GATE-G5 | G5 record PASS |

## 2. Design notes

- **Execution overhead (BENCH-01).** This is the full lifecycle wall time of EXP-001 (a read-only native experiment), split into the executing phase (the experiment's own subprocesses) and everything else (validation, preflight, assertions, evidence writing and fsync, cleanup). It is not compared with any other tool.
- **Recovery campaigns.** These run the FLT scenarios through the normal runner, so every trial produces a verifiable bundle. A failed trial is recorded with its status, and the summary states how many trials failed.
- **Where results go.** Benchmark trials are not written to run history. Campaign output goes under the evidence root (git-ignored). Only the summary numbers, with the campaign ID, go into the tracked reports.
- **Jinja2.** Jinja2 (3.1.6, validated in Phase 0, ADR-01) becomes a declared runtime dependency and is added to `requirements.lock`. It is already present in `.venv`, so nothing new is installed.

## 3. Out of scope for Day 5 (recorded at freeze)

- BENCH-07 (needs FLT-08/09).
- EXP-055/056/057 (class C, VM or guided).
- Kubernetes local run (no cluster; guide only).
- FLT-03/04/05/08/09.
- EXP-037…042.
- Destructive storage (owner authorization).
- Hosted CI (push not authorized).
