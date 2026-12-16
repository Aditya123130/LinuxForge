# Experiments

An experiment is a YAML file that names registered operations, the assertions to check and the cleanup to perform. LinuxForge 1.0 has a fixed plan of 60 experiments, of which 36 are implemented. `linuxforge list` shows each one.

## Environment classes

| Class | Runs in | Implemented in 1.0 |
|---|---|---|
| A | The host: read-only inspection, or files and processes inside a private workspace the run owns | Yes |
| B | Rootless Docker: one container per run, or the Compose service lab | Most; six optional legacy services are not |
| C | A disposable virtual machine | No. Guides only, see [VM storage guide](vm-storage-guide.md) |

## Suites

```bash
.venv/bin/linuxforge run --suite smoke
.venv/bin/linuxforge run --suite filesystem
```

| Suite | Contents | Needs |
|---|---|---|
| `smoke` | Three fast native checks | Nothing extra |
| `system`, `filesystem`, `bash` | Native system, file and Bash experiments | Nothing extra |
| `lab`, `virtualization` | Single-container experiments and resource limits | `make lab-image` |
| `network`, `services`, `day3` | DNS, SSH, sockets, Apache/PHP and MariaDB | `make lab-images`, `linuxforge lab up` |
| `faults` | The three native fault scenarios | Nothing extra |
| `day4` | All five fault scenarios | Both images and `linuxforge lab up` |

`day2` runs every experiment of the original second milestone. Suites are defined in [suites.yaml](../experiments/suites.yaml).

## What a definition looks like

This is a shortened [EXP-009](../experiments/filesystem/EXP-009.yaml):

```yaml
schema_version: 1
id: EXP-009
name: File permissions
description: Change permission bits in an owned workspace and check what the kernel allows.
backend: native
requires: [non_root]
timeout_seconds: 30
syllabus: [LAB02-07]
requirements: [EXP-009, FS-007]
operations:
  - id: create
    op: ws_create_file
    args: {name: probe.txt, mode: "0644"}
  - id: to_readonly
    op: ws_chmod
    args: {name: probe.txt, mode: "0400"}
assertions:
  - {id: created_mode, ref: create.mode, check: equals, expected: "0644"}
  - {id: chmod_applied, ref: to_readonly.after, check: equals, expected: "0400"}
cleanup:
  - id: remove_probe
    op: ws_remove
    args: {name: probe.txt}
evidence:
  capture_output: true
```

- `op` must name an operation in the closed registry. There is no way to write a shell command in YAML.
- Arguments are validated by a strict model for each operation. Unknown fields are rejected.
- Assertions compare recorded outputs with a closed set of checks. A missing value or a type mismatch fails.

## How a run is decided

A run is `PASS` only if every mandatory assertion passed and cleanup was verified. The worst outcome wins, in the order `ERROR`, `TIMEOUT`, `FAIL`, `BLOCKED`, `SKIP`, `PASS`.

"Implemented" means that a valid definition exists. "Verified" means that an intact `PASS` record from the current version exists in your evidence directory. `linuxforge coverage` reports them separately.

## Evidence bundles

Each run writes one directory:

| File | Contents |
|---|---|
| `result.json` | Outcome, reason, timings and recorded steps |
| `assertions.json` | Every check with expected and observed values |
| `recovery.json` | Fault and recovery phases, or an explicit "not applicable" |
| `cleanup.json` | Cleanup steps and whether they were verified |
| `environment.json` | Redacted description of the host |
| `experiment.yaml` | The exact definition that ran |
| `metrics.csv`, `stdout.log`, `stderr.log` | Measurements and captured output |
| `report.html` | Offline report |
| `manifest.json`, `SHA256SUMS` | File list, source revision and checksums |

Six example bundles are in [docs/evidence/runs](evidence/runs/). They are historical records from earlier 1.0 builds.
