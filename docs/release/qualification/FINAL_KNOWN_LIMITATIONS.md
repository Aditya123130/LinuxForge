# LinuxForge 1.0.0: final known limitations

The authoritative list is `docs/limitations.md`. This file summarises it for the release decision and adds what the final qualification established. Nothing here is a defect awaiting correction: every known defect (60) is closed (`docs/release/qualification/FINAL_DEFECT_STATUS.md`).

## Scope (not implemented and not claimed)

| Item | Implemented | Not implemented |
|---|---|---|
| Experiments | 36 of 60 | 24 optional targets (class C VM labs, legacy-protocol services EXP-037..042, and others; `linuxforge list` shows each as planned) |
| Fault scenarios | 5 of 10 | FLT-03, 04, 05, 08, 09 |
| Benchmark campaigns | 7 of 8 | BENCH-07 |

**Class C (VM only).** SELinux, firewalld, partitioning, LVM, RAID, LUKS, IP configuration, bridging, NFS and DHCP are not automated. They are documented or guided only. The Rocky VM is boot-qualified, nothing more.

**Not automated.** `su` to root and `sudo` (SEC-004). Destructive storage. Disk-I/O limits (`io.max` and `cpuset` are unavailable in rootless Docker on this host).

## Environment

- **One host.** Verified on one host: Ubuntu 26.04 under WSL2, x86_64, rootless Docker. Timings include hypervisor noise and are not comparable across machines.
- **CI.** The GitHub Actions workflow has never run on GitHub. `make ci` runs its steps locally.
- **Python.** CPython 3.12, 3.13 and 3.14 are qualified locally (`docs/release/final/python_compat_1.0.0_2026-12-09.txt`). Other implementations and versions are untested.

## Security (see `SECURITY.md` and `docs/release/human_review/THREAT_MODEL.md` §5)

- **Workspace races.** Same-user races on the workspace are narrowed, not eliminated.
- **Evidence.** SHA256SUMS proves integrity, not authorship. Bundles are not signed.
- **Dependencies.** Pinned by exact version, not by hash. No vulnerability database was queried.
- **Lab services.** Not hardened for network exposure. They bind to 127.0.0.1 only.
- **Review status.** All engineering security testing was internal self-review. A separate AI-assisted source review found four issues (LF-REV-001..004); all are corrected, but that review is not a human attestation. No independent human review has taken place (A11, A18).
- **Renames.** Workspace renames need `renameat2(RENAME_NOREPLACE)`. Where the C library or filesystem lacks it, renames are refused (LF-REV-003).

## Frontend

- **Browser coverage.** Chromium only (Playwright) at 4 viewports, with axe-core. No Firefox or WebKit run, and no real screen-reader test.
- **Accessibility.** Automated checks do not prove WCAG conformance.

## Review archive

The archive is the exact tracked tree of the reviewed commit. It intentionally keeps:
- the owner's GitHub repository origin, named in `CONTRIBUTING.md`, `docs/history/development/PHASE_0_FINAL_REPORT.md` and `docs/history/phase0/closure_verification_2026-12-08.txt`;
- the WSL NAT subnet and gateway recorded in the Phase 0 environment probes. The host's own addresses there are redacted.

Removing these would make the archive differ from the commit. The owner may decide otherwise before sending it.

## Owner deliverables not finalised by engineering

These carry release-candidate (`1.0.0rc1`) figures and placeholders for the owner:
- the academic report (`private academic report (outside the software repository)`);
- the presentation (`private academic presentation (outside the software repository)`).

Both belong to A19 and A20, which the owner completes.
