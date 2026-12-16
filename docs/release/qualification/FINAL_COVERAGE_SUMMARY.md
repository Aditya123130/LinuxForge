# LinuxForge 1.0.0: final coverage summary

**Run.** The full suite ran on the corrected 1.0.0 source (`a4366b7`, the commit G7 r3 qualified, clean tree) with `pytest --cov=linuxforge` and branch coverage on. Rootless Docker and Chromium were available, so nothing was skipped. Result: **1,196 passed**, 0 failed, 0 skipped. One warning was raised: a TLS 1.1 deprecation warning from the test that checks the lab refuses TLS 1.1. It is intended.

**Record.** `docs/release/final/coverage_1.0.0_2026-12-09_r3.txt` (per-module table). The run on `502a959` (`coverage_1.0.0_2026-12-09.txt`: 95.82% line, 90.32% branch) is kept as a superseded record.

| Measure | Covered | Total | Percent |
|---|---|---|---|
| Lines | 5,953 | 6,214 | **95.80%** |
| Branches | 1,610 | 1,780 | **90.45%** |

**Comparison.** The rc1 baseline (`0ea8631`) gave line 95.81% and branch 90.31%. The final-campaign fixes (FIN-DEF-001..003) and the review corrections (LF-REV-001..003) each came with their own tests, so coverage held.

## Security-critical modules (`scripts/coverage_summary.py --critical`)

| Module | Line | Branch |
|---|---|---|
| core/recovery.py, evidence/verify.py, safety/guards.py | 100% | 100% |
| backends/docker.py | 100% | 98.2% |
| core/schema.py | 99.6% | 99.0% |
| evidence/writer.py | 98.9% | 95.8% |
| core/registry.py | 98.8% | 95.8% |
| safety/storage.py | 98.7% | 97.6% |
| core/workspace.py | 98.1% | 97.1% |
| core/yamlsafe.py | 97.0% | 93.8% |
| core/executor.py | 95.8% | 92.0% |

## Lowest-covered modules

| Module | Line coverage | Why |
|---|---|---|
| `__main__.py` | 0% | `python -m linuxforge` shim. The console entry point is tested instead |
| `backends/native.py` | 75.0% | |
| `core/capabilities.py` | 82.1% | Host-specific discovery branches |
| `evidence/provenance.py` | 82.4% | |
| `lab/environment.py` | 84.5% | Lab error paths that need a failing Docker daemon |
| `operations/virtualization.py` | 85.0% | KVM-dependent branches |

## Exclusions

There is **no** `omit` list. There are three `# pragma: no cover` lines, each with a stated reason:

| Location | Reason |
|---|---|
| `core/executor.py:296` | Pipes are always requested, so the `None` case is unreachable |
| `core/history.py:120` | No older history schema exists in 1.0 |
| `core/lifecycle.py:408` | The caller guards it |

No exclusion was added in the final campaign or in the review corrections.
