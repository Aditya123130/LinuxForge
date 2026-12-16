# LinuxForge 1.0.0

Released 2026-12-16. Licence: Apache-2.0.

LinuxForge is a command-line toolkit that runs defined Linux experiments, breaks things it owns on purpose, repairs them, and records the result in files you can verify.

![Verification overview](https://raw.githubusercontent.com/Aditya123130/LinuxForge/v1.0.0/docs/images/dashboard-overview.png)

## Highlights

- **36 experiments** covering files, processes, networking, services, Bash and containers, defined in YAML and limited to a closed set of typed operations
- **5 fault scenarios** that inject a fault, detect it, recover and verify the result
- **Checksummed evidence** for every run, with personal details redacted
- **Offline HTML reports** and a verification overview, with no server or external assets
- **A local service lab** in rootless Docker: DNS, SSH, Apache/PHP and MariaDB
- **7 benchmark campaigns** of 30 measured trials each, published with their raw data
- **1,246 automated tests**, with about 96% line coverage

## Install

You need Linux or WSL2, Python 3.12 or later, and an ordinary user account. Download the wheel below, then run:

```bash
python3 -m venv linuxforge-env
linuxforge-env/bin/python -m pip install ./linuxforge-1.0.0-py3-none-any.whl
linuxforge-env/bin/linuxforge doctor
linuxforge-env/bin/linuxforge run EXP-001
linuxforge-env/bin/linuxforge fault FLT-07
```

To use the Docker lab, clone the repository and follow the [installation guide](https://github.com/Aditya123130/LinuxForge/blob/v1.0.0/docs/installation.md). LinuxForge is not on PyPI.

## Files

| File | Contents |
|---|---|
| `linuxforge-1.0.0-py3-none-any.whl` | Package to install |
| `linuxforge-1.0.0.tar.gz` | Source package |
| `sbom.cdx.json` | Runtime dependencies and their licences (CycloneDX) |
| `SHA256SUMS` | Checksums. Check with `sha256sum -c SHA256SUMS` |

## Please know

- **No independent human review yet.** The security review (A11) and code review (A18) are still outstanding. The owner chose to release with that stated openly. Internal and AI-assisted checks do not replace those reviews.
- This is educational software, not a security sandbox or a production tool.
- It was verified on one machine: Ubuntu 26.04 under WSL2, x86_64. Hosted CI also runs the tests that need neither Docker nor a browser, on Ubuntu 24.04.
- 24 planned experiments, 5 fault scenarios and one benchmark are not implemented. Most need a virtual machine.
- Checksums show that files are unchanged, not who made them.

The [limitations](https://github.com/Aditya123130/LinuxForge/blob/v1.0.0/docs/limitations.md) page has the full list. LinuxForge was developed under its owner's direction with extensive use of AI coding agents.
