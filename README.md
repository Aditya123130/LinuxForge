# LinuxForge 1.0.0

**Build. Break. Recover. Verify.** A Linux experimentation CLI for reproducible experiments, controlled fault recovery and checksummed evidence with offline HTML reports.

Run read-only host experiments or use an owned workspace; explore DNS, SSH, Apache/PHP and MariaDB in a disposable rootless Docker lab. Experiment YAML binds to typed, allowlisted operations. No arbitrary shell is accepted from YAML.

**Status:** educational software, version 1.0.0; no official tag or release. Independent human security and code reviews **A11/A18 remain pending**. The fixed catalogue has 36 implemented experiments, five accepted fault scenarios and seven historically qualified benchmark campaigns. Class C VM topics are guided-only. See [limitations](LIMITATIONS.md).

## Install and run

Use Linux x86_64 and Python 3.12+. The qualified environment is Ubuntu under WSL2. Keep the checkout and evidence on the Linux filesystem, outside protected Windows mounts such as `/mnt/c`. Never run as root.

```bash
git clone https://github.com/Aditya123130/LinuxForge.git
cd LinuxForge
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m pip install -e . --no-deps
.venv/bin/linuxforge --version
.venv/bin/linuxforge doctor
.venv/bin/linuxforge list
.venv/bin/linuxforge run EXP-001
```

The run prints an evidence directory. Substitute its actual run ID:

```bash
.venv/bin/linuxforge verify-evidence evidence/<run-id>
.venv/bin/linuxforge report evidence/<run-id> -o report.html
.venv/bin/linuxforge coverage --html overview.html
```

Open these static HTML files locally. Verification proves integrity, not authorship. A failed recovery or unverified cleanup cannot count as PASS.

## Architecture

```mermaid
flowchart LR
  YAML[Experiment YAML] --> Schema[Strict schema and closed registry]
  Schema --> Lifecycle[Preflight, execute, assert and cleanup]
  Lifecycle --> Native[Native: read-only host or owned workspace]
  Lifecycle --> Docker[Rootless Docker: disposable labelled resources]
  Lifecycle --> Evidence[JSON, CSV and SHA-256 manifest]
  Evidence --> Report[Verified offline HTML report]
```

![Actual LinuxForge 1.0.0 fault report, historical evidence](docs/release/final/screenshots/run_FLT-07_1.0.0_1280.png)

[More screenshots and provenance](docs/release/final/screenshots/README.md) · [Architecture](ARCHITECTURE.md)

## Docker and controlled recovery

Class B experiments need rootless Docker, a `rootless` context and Compose v2. Run from the checkout, with no other LinuxForge session using the lab:

```bash
make lab-images
.venv/bin/linuxforge lab up
.venv/bin/linuxforge run --suite day3
.venv/bin/linuxforge fault FLT-01
.venv/bin/linuxforge lab down
```

The lab publishes only on loopback. Cleanup checks owned resources; it never performs global Docker prune. Native file recovery is available with `linuxforge fault FLT-07`. Discover benchmarks with `linuxforge benchmark --list`.

## Documentation

The README introduces the software; the Wiki provides guides; [repository documentation](docs/README.md) retains technical records, traceability and original evidence.

**Wiki navigation prepared for review:** the feature is enabled, but this environment has not yet confirmed the published Home or guide URLs. These proposed URLs must be rechecked after Wiki initialization/publication; the repository documentation remains the usable reference meanwhile.

| Guide | Wiki page |
|---|---|
| Home | [Home](https://github.com/Aditya123130/LinuxForge/wiki/Home) |
| Installation | [Installation](https://github.com/Aditya123130/LinuxForge/wiki/Installation-Guide) |
| Quick Start | [Quick Start](https://github.com/Aditya123130/LinuxForge/wiki/Quick-Start) |
| CLI Reference | [CLI Reference](https://github.com/Aditya123130/LinuxForge/wiki/CLI-Reference) |
| Architecture | [Architecture](https://github.com/Aditya123130/LinuxForge/wiki/Architecture) |
| Experiments | [Experiments](https://github.com/Aditya123130/LinuxForge/wiki/Experiments) |
| Docker and LAMP | [Docker and LAMP](https://github.com/Aditya123130/LinuxForge/wiki/Rootless-Docker-and-LAMP) |
| Security | [Security](https://github.com/Aditya123130/LinuxForge/wiki/Security-Model) |
| Benchmarking | [Benchmarking](https://github.com/Aditya123130/LinuxForge/wiki/Benchmarks) |
| Fault Recovery | [Fault Recovery](https://github.com/Aditya123130/LinuxForge/wiki/Fault-Recovery) |
| Release Status | [Release Status](https://github.com/Aditya123130/LinuxForge/wiki/Release-Status) |
| Evidence and Reports | [Evidence and Reports](https://github.com/Aditya123130/LinuxForge/wiki/Evidence-and-Reports) |
| Testing and Validation | [Testing and Validation](https://github.com/Aditya123130/LinuxForge/wiki/Testing-and-CI) |
| Troubleshooting | [Troubleshooting](https://github.com/Aditya123130/LinuxForge/wiki/Troubleshooting) |

## Validation and results

Fresh maintenance baseline: **1,196 passed, zero failed or skipped**, including rootless Docker and 26 Chromium tests on Ubuntu 26.04.1 / WSL2 and Python 3.14.4. The [maintenance validation record](docs/release/maintenance/README.md) distinguishes this from the final changed-tree checks, package installs and hosted CI.

```bash
make check
make ci
```

Historical benchmark measurements describe one WSL2 host, not fresh timings: process recovery median 51.6 ms; Apache recovery 2170.65 ms. [Raw trials and method](docs/day5/benchmarks/INDEX.md). Maintenance checks independently verified all seven campaign manifests, trial counts and summary arithmetic.

## Safety and contribution

Read [SECURITY.md](SECURITY.md), [safety boundaries](SAFETY_BOUNDARIES.md) and [CONTRIBUTING.md](CONTRIBUTING.md). LinuxForge refuses root execution, protects host storage, confines workspace operations and uses bounded subprocesses. It is not a hardened sandbox or production platform. Other Linux distributions, architectures and VM-only topics are not independently qualified.

Claude Code performed the original engineering under owner direction. Codex subsequently performed authorized repository organization, documentation maintenance and validation. AI checks do not replace the outstanding independent human reviews. Academic deliverables A19/A20 are [outside public software scope](docs/release/ACADEMIC_SCOPE.md).

## License

[Apache-2.0](LICENSE). [Release notes](RELEASE_NOTES.md) · [Changelog](CHANGELOG.md) · [Human review handover](FINAL_HUMAN_ACCEPTANCE_GUIDE.md)
