# LinuxForge

**Reproducible Linux experiments, controlled fault recovery and verifiable evidence from a local command-line toolkit.**

[![CI](https://github.com/Aditya123130/LinuxForge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Aditya123130/LinuxForge/actions/workflows/ci.yml)
[![Release 1.0.0](https://img.shields.io/badge/release-1.0.0-blue)](https://github.com/Aditya123130/LinuxForge/releases/tag/v1.0.0)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
![Python 3.12 to 3.14](https://img.shields.io/badge/python-3.12%20to%203.14-blue)

LinuxForge runs small, defined Linux experiments, breaks things it owns on purpose, repairs them, and records what happened in checksummed files you can check later.

> **Status:** [version 1.0.0](https://github.com/Aditya123130/LinuxForge/releases/tag/v1.0.0), feature-complete educational software. Independent human security and code reviews (A11 and A18) are still outstanding.

![LinuxForge verification overview showing coverage, recovery phases and recent records](docs/images/dashboard-overview.png)

*Real output of `linuxforge coverage --html`, opened from disk. [How the screenshots were made](docs/images/README.md)*

## What it does

- **Experiments as data.** YAML definitions use a closed set of typed operations. No shell command can come from a definition.
- **Fault, detection, recovery, proof.** A scenario passes only if the fault was confirmed, the service was restored and cleanup was verified.
- **Evidence you can check.** Each run writes its results, a redacted environment record and SHA-256 checksums.
- **Offline reports.** HTML pages that need no server, network or external assets.
- **A local service lab.** DNS, SSH, Apache/PHP and MariaDB in rootless Docker, published only on `127.0.0.1`.
- **Measured recovery times.** Benchmark campaigns keep every raw trial.

Version 1.0 implements 36 of 60 planned experiments, 5 of 10 fault scenarios and 7 of 8 benchmark campaigns. The rest are listed in the [limitations](docs/limitations.md).

## Quick start

On Linux or WSL2, with Python 3.12 or later, as an ordinary user:

```bash
git clone https://github.com/Aditya123130/LinuxForge.git
cd LinuxForge
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m pip install -e . --no-deps
.venv/bin/linuxforge doctor
.venv/bin/linuxforge run EXP-001
.venv/bin/linuxforge fault FLT-07
```

Check the newest evidence and open the reports:

```bash
bundle=$(ls -d evidence/2*/ | tail -1)
.venv/bin/linuxforge verify-evidence "$bundle"
.venv/bin/linuxforge report "$bundle" -o report.html
.venv/bin/linuxforge coverage --html overview.html
```

No Docker is needed for this. The [quick start guide](docs/quick-start.md) explains each step.

## Supported environment

| | |
|---|---|
| Verified | Ubuntu 26.04 on WSL2, x86_64, Python 3.12 to 3.14, rootless Docker 29.1 |
| Hosted CI | Ubuntu 24.04, Python 3.12 to 3.14, without Docker and browser tests |
| Windows | Only inside WSL2, with the checkout in the Linux filesystem |
| Not verified | Other distributions and architectures |

[Installation](docs/installation.md) covers WSL2, rootless Docker and building a wheel.

## Common commands

| Command | Purpose |
|---|---|
| `linuxforge list` | Show the experiment catalogue |
| `linuxforge inspect EXP-009` | See what an experiment does before running it |
| `linuxforge run --suite filesystem` | Run a group of experiments |
| `linuxforge fault --list` | Show the fault scenarios |
| `linuxforge benchmark BENCH-03` | Measure process recovery over 30 trials |
| `linuxforge history` | Show recent runs |

All commands and exit codes are in the [CLI reference](docs/cli-reference.md).

## How it works

```mermaid
flowchart LR
  YAML[Experiment YAML] --> Check[Strict schema and operation registry]
  Check --> Run[Preflight, run, assert, recover, clean up]
  Run --> Native[Host: read-only or private workspace]
  Run --> Bundle[Evidence bundle with checksums]
  Run --> Docker[Rootless Docker lab]
  Bundle --> Pages[Offline reports and overview]
```

The [architecture](docs/architecture.md) describes the packages and design decisions.

## Evidence and reports

![Recovery section of a fault scenario report, with each measured phase](docs/images/recovery-report.png)

`linuxforge report` verifies a bundle before it renders the page. A failed recovery or unverified cleanup is never shown as a pass, and missing data is labelled as missing. Checksums prove that files are unchanged, not who created them. See [Dashboard and reports](docs/dashboard.md).

## Service lab

With [rootless Docker](docs/installation.md#rootless-docker-optional) set up, run from the checkout:

```bash
make lab-images
.venv/bin/linuxforge lab up
.venv/bin/linuxforge run --suite day3
.venv/bin/linuxforge fault FLT-01
.venv/bin/linuxforge lab down
```

`lab down` removes only LinuxForge's own containers and networks, and checks that none are left.

## Safety

LinuxForge refuses to run experiments as root, never uses `sudo`, does not change host settings, and acts only on files, processes and containers it owns. It is learning software, **not** a security sandbox or a production tool. Read the [security policy](SECURITY.md) and [safety boundaries](docs/safety-boundaries.md).

## Tests

```bash
make check
make ci
```

`make check` runs linting, strict type checks, ShellCheck and the full test suite. `make ci` runs the hosted CI steps locally, without Docker. See [Development](docs/development.md).

## Documentation

| Topic | Guides |
|---|---|
| Start | [Installation](docs/installation.md), [quick start](docs/quick-start.md), [troubleshooting](docs/troubleshooting.md) |
| Use | [CLI](docs/cli-reference.md), [experiments](docs/experiments.md), [fault recovery](docs/fault-recovery.md), [benchmarks](docs/benchmarks.md), [reports](docs/dashboard.md) |
| Understand | [Architecture](docs/architecture.md), [safety](docs/safety-boundaries.md), [limitations](docs/limitations.md), [test strategy](docs/test-strategy.md) |
| Check | [Example evidence](docs/evidence/runs/), [benchmark data](docs/evidence/benchmarks/INDEX.md), [qualification records](docs/release/qualification/README.md) |

The [documentation index](docs/README.md) lists everything.

## Contributing

Version 1.0 has a fixed scope. Reproducible bug reports and documentation fixes are welcome; new features are not planned. See [CONTRIBUTING.md](CONTRIBUTING.md).

LinuxForge was built for the ETL403 Skill Lab Linux course under the owner's direction, with extensive use of AI coding agents. AI checks are not a substitute for the outstanding human reviews.

## License

[Apache-2.0](LICENSE)
