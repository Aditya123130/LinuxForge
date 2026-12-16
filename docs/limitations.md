# Limitations

LinuxForge 1.0 is the fixed result of a seven-day educational campaign for ETL403 Skill Lab Linux. This file states what it does not do, so that no result is read as more than it is.

## Nature of the tool

- **Educational, not production.** It is not a hardened sandbox, an intrusion-detection system, a configuration-management tool or a benchmark suite for other hosts (SAFE-10, BM-10).
- **Results describe one host.** The evidence was produced on Ubuntu 26.04 under WSL2 (Hyper-V), with rootless Docker. Timings include hypervisor and timer noise, and are not extrapolated to other systems.

## Scope implemented

| Plan item | Total | Implemented | Not implemented |
|---|---|---|---|
| Experiments | 60 | 36 | 24 |
| Fault scenarios | 10 | 5 (FLT-01, 02, 06, 07, 10) | 5 (FLT-03, 04, 05, 08, 09) |
| Benchmark campaigns | 8 | 7 | 1 (BENCH-07) |
| Bash lab scripts | — | 27 | — |

"Implemented" means a valid definition exists. Which ones are verified on this host is shown by `linuxforge coverage`, from intact PASS evidence.

The 24 experiments that are not implemented:
- **Class C, disposable VM only:**
  - storage: EXP-021..026, which are BLOCKED until the owner authorizes destructive storage in the VM;
  - IP configuration, DHCP, bridge, forwarding and NFS: EXP-027, 030, 031, 032, 036;
  - SELinux and firewalld: EXP-049..052;
  - network-namespace and VM isolation, and Kubernetes: EXP-055..057.
- **Optional class B services:** Samba, FTP, TFTP, Squid, SMTP and TELNET (EXP-037..042).

## Deliberate boundaries

- No host administration. LinuxForge never changes the host's packages, accounts, services, firewall, routing, host name, bootloader or disks, and never runs sudo. Experiments that need such changes run in a container or the disposable VM, or are documented as guides.
- **su to root and sudo** (SEC-004) are not automated. su between lab accounts is verified; becoming root needs an interactive password prompt.
- **Guided demonstrations and case studies** are not experiments. KVM/QEMU (ADV-02) is DEMONSTRATED. VirtualBox/Xen, Kubernetes, IoT operating systems, the public clouds, OpenStack and serverless (ADV-03, ADV-05..12) are DOCUMENTED. None counts as verified.
- **Container checks are not host SELinux enforcement** (SAFE-16).
- **io.max and cpuset** are not available in rootless Docker on this host. Disk-I/O limits are not tested.

## Evidence and security

- SHA256SUMS and `manifest.json` prove that a bundle was not modified after writing. They do not prove who wrote it; the bundles are not signed.
- Redaction covers the host name, user name, home path, host IP addresses and MACs. It cannot recognise secrets that an experiment author puts into free-text fields.
- A same-user process can race LinuxForge's owned workspace. The design narrows that window but cannot close it.
- All engineering reviews, including the security campaign, were internal self-reviews by Claude Code during the original campaign. A separate AI-assisted source review of the 1.0.0 archive found five issues (LF-REV-001..005), all corrected with regression tests. It is not a human attestation. The independent human reviews for A11 and A18 are outstanding.
- Workspace renames need `renameat2(RENAME_NOREPLACE)` (glibc 2.28 or later, and a filesystem that supports it, such as ext4, tmpfs, xfs or btrfs). Where it is unavailable, a rename is refused rather than done unsafely.

## Rendered pages

- Reports and the `coverage --html` overview were checked in one browser engine (headless Chromium, through Playwright) on one host, with axe-core. Firefox, WebKit and screen readers were not tested, and no formal WCAG audit was done.
- The overview is a snapshot of recorded evidence, not a live view; its lab section shows previous verification results. Links open each bundle's own `report.html`, which keeps the design it was written with (historical bundles are never rewritten).
- Browser tests need the Playwright Chromium build (`playwright install chromium`, a download); without it they are skipped with a reason.

## Process

- The CI workflow (`.github/workflows/ci.yml`) runs on GitHub for Python 3.12, 3.13 and 3.14. The same steps run locally through `make ci`.
- Hosted runners have no rootless Docker context, so they do not run the Docker tests. They install no Chromium, so the browser tests are skipped there. No VM test exists in CI. A green hosted run therefore covers less than a local `make check`.
- The supply chain is pinned by exact versions (`requirements.lock`), not hashes. The GitHub Actions are pinned by tag, not commit SHA. No vulnerability-database scan was run.
