# LinuxForge 1.0 — Safety Boundaries

Binding for every human and agent working on this repository. Derived from MDP p.5–7, p.18, p.22 and the owner's
Phase 0 instructions. Requirement IDs: `SAFE-01…16` in `docs/traceability/REQUIREMENTS_MATRIX.md`. LinuxForge is educational
software, not a hardened sandbox (SAFE-10).

## 1. Authorization tiers
| Tier | What | Who may do it | Approval |
|---|---|---|---|
| T0 Read-only inspection | `/proc`, `/sys`, `uname`, `lsblk`, `ip -br addr`, `systemctl status`, `apt-cache policy`, `apt-get -s` | LinuxForge, agents | None |
| T1 Project-owned workspace | Files and processes created by LinuxForge under its workspace, tracked in the ownership ledger | LinuxForge, agents | None (tested guards required) |
| T2 Project-owned containers | Labelled Docker resources in Compose project `linuxforge` | LinuxForge, agents | One-time approval of the Docker access mode |
| T3 Disposable VM | Rocky VM, its virtual disks and guest configuration | LinuxForge (guided/SSH), agents | Approval of VM setup; destructive guest labs run only in the VM |
| T4 Privileged host action | `sudo`, apt install/remove, group changes, service enable/disable, udev, modprobe | **Human only** | Explicit per-action approval, exact command shown first |
| T5 Forbidden | See §3 | Nobody | — |
| Outward-facing | `git push`, tags, releases, visibility changes, publishing artifacts, external uploads | Owner (or agent on explicit instruction) | Explicit per-action approval |

## 2. Per-environment permitted operations (MDP p.5)
| Environment | Permitted | Not permitted |
|---|---|---|
| Native (class A) | T0 inspection; T1 workspace files; owned child processes (spawn, renice upward, signal own PIDs only) | Any change outside the workspace; signalling PIDs not in the run ledger; package installs; account, network, mount, firewall, service changes |
| Docker (class B) | Labelled containers, networks, volumes; `cap_drop: ALL` + named minimal caps (e.g. `NET_ADMIN` for the netem container only); mandatory memory/CPU/pids limits; ports on 127.0.0.1 | `--privileged`, `--pid=host`, `--network=host`, `--userns=host`, docker.sock mounts, host mounts other than read-only project paths, `docker system prune`, acting on unlabelled resources |
| Disposable VM (class C) | Virtual disk images, partitions, loop devices, LVM, RAID, LUKS, mounts, SELinux, firewalld, guest networking — all inside the guest | Passing host block devices to the VM; host bridges/taps; exposing guest ports beyond 127.0.0.1 |

## 3. Forbidden (T5)
- Writing to physical drives, Windows partitions, `/mnt/c` system paths, or any unspecified device (`/dev/sd*`, `/dev/nvme*`, `/dev/vd*`, `/dev/mapper/*` on the host) — SAFE-11.
- Changing the host bootloader, account database, firewall, routing, disks, system services (SAFE-04).
- Arbitrary shell from YAML; `shell=True`; string-built commands (SAFE-02).
- Global cleanup (`docker system prune`, `pkill`, `killall`) or killing processes not owned by the run (SAFE-07).
- Silently disabling TLS verification (SAFE-14).
- Exposing TELNET, FTP, TFTP, DHCP, SMTP or Samba to public, home or campus networks (SAFE-06).
- Treating container checks as evidence of host SELinux enforcement (SAFE-16).
- Touching other projects (including PulseBridge-Perf) or other WSL distributions.
- Fabricating results, screenshots, CI runs, coverage, benchmarks or test counts.

## 4. Stop conditions (MDP p.18, SAFE-12)
Stop the campaign immediately and ask the owner if:
1. Ownership or isolation of a target cannot be proven.
2. An operation might affect an external system or network.
3. Cleanup failed and later runs would be unsafe.
4. A command would require T4 privileges that have not been approved for that exact action.
5. Evidence would contain unredactable personal data.

## 5. Data protection
- Redact hostname, username, home path, host IPv4 addresses, MAC-derived IPv6 addresses and secrets in all tracked or published files (SAFE-09). Raw unredacted evidence stays local and git-ignored.
- Lab credentials are generated per lab, stored outside Git (`.gitignore`), never printed in reports.
- HTML reports escape all untrusted content (EVD-015); no public server.
- The governing PDFs are never committed (`.gitignore`); their integrity is tracked by checksum.

## 6. Approved decisions log
| Date | Decision | By |
|---|---|---|
| 2026-12-06 | Phase 0 documentation, probe fix, project venv authorised; Docker approved *in principle* only | Owner |
| 2026-12-06 | Git init, origin, `.gitignore`, Apache-2.0 LICENSE authorised; no push/tag/visibility change | Owner |
| 2026-12-08 (observed) | docker.io, docker-compose-v2, QEMU, cloud-image-utils installed; user added to `kvm`; **not** to `docker`; git identity set locally | Owner (performed outside the agent) |
| Pending | Docker access mode, KVM device fix, Rocky image download, first commit, any push | Owner |
