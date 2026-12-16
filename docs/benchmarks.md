# Benchmarks

A campaign repeats one experiment or fault scenario: 3 warm-ups, then 30 measured trials. Every trial is kept, including failures.

```bash
.venv/bin/linuxforge benchmark --list
.venv/bin/linuxforge benchmark BENCH-03
```

For a quick look, use fewer trials. The result is then marked as not qualifying:

```bash
.venv/bin/linuxforge benchmark BENCH-02 --repeat 5
```

Campaigns are written to `evidence/benchmarks/` with `trials.csv` (raw trials), `summary.csv`, `campaign.json` (method, environment, summary) and an HTML report. They are verified and rendered like run bundles:

```bash
campaign=$(ls -d evidence/benchmarks/2*/ | tail -1)
.venv/bin/linuxforge verify-evidence "$campaign"
.venv/bin/linuxforge report "$campaign" -o campaign.html
```

## Recorded results

Seven qualifying campaigns from 2026-12-08 are tracked with their raw data in the [benchmark index](evidence/benchmarks/INDEX.md). Downtime in milliseconds:

| Campaign | Median | P95 |
|---|---|---|
| BENCH-02 Permission restoration | 0.2 | 0.4 |
| BENCH-06 File restoration | 12.6 | 15.3 |
| BENCH-03 Process recovery | 51.6 | 52.4 |
| BENCH-05 Container recovery | 506.6 | 748.4 |
| BENCH-04 Apache recovery | 2170.65 | 2363.8 |

BENCH-01 measures execution overhead and BENCH-08 report generation, so they are not downtimes. BENCH-07 is not implemented.

## Reading the numbers

- They describe one WSL2 host on one day. Do not compare them with other machines or treat them as performance claims.
- Downtime is bounded by how often the probe polls.
- With 30 trials, P95 is the nearest-rank value. P99 is not reported.

The full method is in the [test strategy](test-strategy.md), section 5.
