# Day 5 benchmark campaigns (raw data, tracked copy)

Copied unchanged from the local evidence root (`evidence/benchmarks/`, git-ignored). Each directory is one campaign: `campaign.json` (method, BM-01 environment, summary), `trials.csv` (every warm-up and measured trial), `summary.csv`, `report.html`, `manifest.json` and `SHA256SUMS`. Verify a directory with `linuxforge verify-evidence <dir>`. The per-trial run bundles stayed local; their run IDs are in `trials.csv`.

Executed 2026-12-08 on commit `63e2a1c` (clean working tree), WSL2 host, rootless Docker. The results describe this host only (BM-10).

| Benchmark | Campaign directory | Target | Status | Trials | Headline metric: median / P95 (min-max) |
|---|---|---|---|---|---|
| BENCH-01 Execution overhead | `20261208T122721Z-92b1bd71` | EXP-001 | PASS (qualifying: True) | 3 + 30 | overhead_ms 67.7394 / 92.5393 ms (62.1497-101.3185) |
| BENCH-02 Permission validation and restoration | `20261208T122734Z-741653a6` | FLT-06 | PASS (qualifying: True) | 3 + 30 | downtime_ms 0.2 / 0.4 ms (0.2-0.4) |
| BENCH-03 Process recovery | `20261208T122724Z-af9545b3` | FLT-02 | PASS (qualifying: True) | 3 + 30 | downtime_ms 51.6 / 52.4 ms (51.2-52.4) |
| BENCH-04 Apache recovery | `20261208T122918Z-2cda4439` | FLT-01 | PASS (qualifying: True) | 3 + 30 | downtime_ms 2170.65 / 2363.8 ms (1953.0-2364.0) |
| BENCH-05 Container recovery | `20261208T122739Z-8dadae67` | FLT-10 | PASS (qualifying: True) | 3 + 30 | downtime_ms 506.6 / 748.4 ms (392.5-811.9) |
| BENCH-06 File restoration | `20261208T122730Z-17df5f37` | FLT-07 | PASS (qualifying: True) | 3 + 30 | downtime_ms 12.6 / 15.3 ms (7.8-15.4) |
| BENCH-08 Report generation | `20261208T122738Z-0b5b7319` | EXP-001 | PASS (qualifying: True) | 3 + 30 | total_ms 1.1412 / 1.3417 ms (0.9963-1.3549) |
