# LinuxForge 1.0 — Environment Readiness

Assessment date: 2026-12-08 (re-probe after a WSL restart; first probe 2026-12-06). All probes were **read-only**: no
sudo, no installs, no group or service changes by the agent. Evidence (redacted: hostname, username, host IPv4, MAC-derived IPv6):

| File | What it proves |
|---|---|
| `docs/phase0/environment_probe.txt` | Probe revision 1 output, 2026-12-06. Preserved unmodified as historical evidence; git-ignored (unredacted IP); hash in `docs/phase0/SHA256SUMS` |
| `docs/phase0/environment_probe_corrected.txt` | Revision 2 (SELinux fix), 2026-12-06 |
| `docs/phase0/environment_probe_2026-12-08.txt` | Revision 2, 2026-12-08 (current) |
| `docs/phase0/readiness_probe.txt` | Docker/systemd/KVM readiness, 2026-12-06 |
| `docs/phase0/readiness_probe_2026-12-08.txt` | Readiness probe revision 2, 2026-12-08 (current) |
| `docs/phase0/python_dependency_validation.txt` | Dependency smoke tests on CPython 3.12/3.13/3.14 |
| `docs/phase0/test_env_probe_output.txt` | SELinux detection regression test (24/24 PASS) |

Re-run: `bash docs/phase0/env_probe.sh`, `bash docs/phase0/readiness_probe.sh`, `bash docs/phase0/test_env_probe.sh`.

## 1. Platform
| Item | Observed | Assessment |
|---|---|---|
| Distribution | Ubuntu 26.04.1 LTS (resolute), WSL distribution `Ubuntu` | Primary host per MDP p.3 |
| Kernel | 6.18.33.2-microsoft-standard-WSL2, WSL 2.7.14 | Modern; cgroup v2; user namespaces OK |
| CPU / RAM / swap | 16 vCPU (Ryzen 7 5800H, AMD-V), 9.6 GiB, 3 GiB | Sufficient for Docker lab + one 3 GiB VM |
| Project disk | ext4, ~840 GB free | Project must stay on ext4 (not `/mnt/c` 9p: POSIX permission/ACL semantics differ) |
| Init | systemd 259, `running` (was `degraded` on 12-06, see §5) | Docker and service units supported |
| Privilege | uid 1000; sudo requires a password | Agent cannot and must not escalate; every privileged step is a human action |
| Unprivileged user+net namespaces | Work (`unshare --user --map-root-user --net`) | Enables PCR-01 (namespace labs without root) |
| Network | NAT `eth0` in 172.28.0.0/20; resolver 10.255.255.254 | Lab subnets must avoid these and Docker's 172.17.0.0/16 |

## 2. Toolchain
| Tool | State | Needed for |
|---|---|---|
| Python | 3.14.4 system; no system pip; `venv` works | Core. Deps live only in `.venv/` |
| Project `.venv` | typer 0.29.3, rich 15.0.0, pydantic 2.14.4, PyYAML 6.0.4, Jinja2 3.1.6, pytest 9.2.0, pytest-cov 7.1.0, pytest-timeout 2.4.0, ruff 0.17.6, mypy 2.4.1, shellcheck-py 0.11.0.1, build 1.6.1 | `pip check`: no broken requirements |
| Bash / git / make / gcc / gawk / openssl | 5.3.9 / 2.53.0 / present / 15.2.0 / present / 3.5.5 | Scripts, packaging, TLS lab CA |
| ShellCheck | via `shellcheck-py` in `.venv` (no sudo needed) | SCR-QA, CI |
| sqlite3 CLI, jq, setfacl, dig, iperf3, sshd, lsusb/lspci | Missing on host | Deliberately **not** installed on host: these run inside lab containers; Python's `sqlite3` module covers history |
| Docker / Compose | **Installed** (user action between sessions): docker.io 29.1.3, docker-compose-v2 2.40.3, containerd 2.2.2, runc 1.4.0; `docker.service` active+enabled | Current user is **not** in group `docker` → API access denied (§4) |
| QEMU | **Installed**: qemu-system-x86 10.2.1, qemu-utils, cloud-image-utils | VM strategy (§6) |
| kubectl / kind / minikube | Missing | EXP-057 stays guided unless approved |

## 3. Python compatibility (task 4)
Smoke test (`docs/phase0/python_dependency_validation.txt`): imports; pydantic `extra="forbid"` rejects unknown YAML
fields; `yaml.safe_load` rejects `!!python/object` tags; Typer `CliRunner`; Jinja2 autoescape; DeprecationWarnings
treated as errors.

| CPython | Result | Source of interpreter |
|---|---|---|
| 3.14.4 | PASS | system → project `.venv` |
| 3.13.18 | PASS | uv-managed, scratchpad only |
| 3.12.16 | PASS | uv-managed, scratchpad only |

**Proposed support range: `requires-python = ">=3.12"`**, tested on 3.12 and 3.14 in CI (3.13 opportunistically).
Lower bounds pinned on Day 1 from the validated set: `typer>=0.29`, `rich>=15`, `pydantic>=2.14,<3`, `PyYAML>=6.0.4`,
`Jinja2>=3.1.6`; exact versions in `requirements.lock`. Final requirements are frozen only after the Day 1 test
suite passes on 3.12 and 3.14.

## 4. Docker readiness (task 3)
| Check | Result |
|---|---|
| Package source | Ubuntu archive only (`archive.ubuntu.com`, `security.ubuntu.com`, signed by `ubuntu-archive-keyring.gpg`); no third-party Docker repo |
| Availability | docker.io 29.1.3 (resolute-updates/security), docker-compose-v2 2.40.3 — now installed |
| Conflicts | None: no docker-ce/containerd.io/podman-docker/snap docker. docker.io declares `Conflicts: podman-docker` only |
| Daemon | rootful `docker.service` active and enabled; socket `root:docker 0660` |
| Access for current user | **Denied**: not in group `docker` (consistent with the instruction not to add it) |
| Rootless feasibility | **Now feasible.** `dockerd-rootless-setuptool.sh` ships with docker.io; subuid/subgid ranges exist (100000:65536); user systemd manager is active with delegated `cpu memory pids` controllers (resource limits work). Missing: `uidmap` (newuidmap), `rootlesskit`, `slirp4netns` — all in Ubuntu archive |

**Security implications of `docker` group membership.** Anyone who can talk to the rootful daemon can start
`docker run --privileged -v /:/host` and obtain root on the WSL instance (and through `/mnt/c`, write access to the
Windows drive as the mounting user). Group membership is root-equivalent, is not audited by sudo, persists across
sessions, and applies to every process the user runs (including other projects and agents). Rootless Docker runs the
daemon as uid 1000 inside a user namespace: a container breakout yields only the user's own privileges.

**Rootless limitations relevant to LinuxForge:** cannot bind host ports < 1024 (lab uses 127.0.0.1 high ports);
`tc netem` inside containers needs the `sch_netem` module already loaded on the host (no autoload from a user
namespace) — affects only FLT-08 (stretch); slirp4netns adds network overhead (benchmarks must state the mode);
NFS server impossible either way (class C anyway).

**Recommendation:** rootless Docker as the LinuxForge Docker backend (proposal PCR-04); the rootful daemon can stay
installed but unused by the project. Exact commands: `PHASE_0_FINAL_REPORT.md` §8.

## 5. systemd investigation (task 6)
| Date | `is-system-running` | Failed units | Evidence |
|---|---|---|---|
| 2026-12-06 | `degraded` | `user@1000.service` (Result=resources) | 59 failures this boot: `Failed to spawn executor: Device or resource busy`. Its `init.scope` cgroup was populated by 2 processes whose PIDs read as `0` from this PID namespace, i.e. processes outside the session's PID namespace (stale user manager — hypothesis, not proven) |
| 2026-12-08 | `running` | none | After a WSL restart, `user@1000.service` is active; `init.scope` contains visible processes; delegation `cpu memory pids` |

Impact: the system Docker daemon was never affected (system service). The failure blocked `systemctl --user`,
`systemd-run --user` and rootless Docker. It is currently resolved, but it **may recur** after WSL session
re-attachment; it is recorded as risk R-06 with a probe check in `linuxforge doctor`. No corrective action was taken by the agent.

Observation: `uptime -s` (11:14) disagrees with the journal's boot entries (05:44) on 2026-12-08, consistent with
WSL clock adjustment after host sleep (unverified). Benchmarks must use monotonic clocks only (BM-05).

## 6. Virtualization and the VM strategy (task 12)
| Check | Result |
|---|---|
| CPU / modules | AMD-V (`svm`); `kvm_amd` loaded; nested=1, NPT=Y |
| `/dev/kvm` | Present, `crw-rw---- root:sgx` (gid 993) |
| Current user | In group `kvm` (gid 991) — **but the device is owned by `sgx`**, so `open(/dev/kvm, O_RDWR)` fails with EACCES |
| udev rule | `KERNEL=="kvm", GROUP="kvm", MODE="0660"` exists; it was evidently not applied to the node at this boot (cause unverified; WSL creates the node before udev) |
| Windows hypervisors | No VirtualBox or VMware; Hyper-V compute (`vmcompute.exe`) present (WSL itself) |
| QEMU userspace | Installed 10.2.1 + cloud-image-utils |

**KVM is not yet usable.** One privileged corrective action is needed (re-apply udev rule or `chgrp kvm /dev/kvm`),
then re-verify after the next WSL restart. Commands in `PHASE_0_FINAL_REPORT.md` §8.

**VM strategy (class C):** one disposable Rocky Linux GenericCloud VM (RHEL family: SELinux enforcing, firewalld,
dnf/rpm) under QEMU/KVM inside WSL, entirely user-mode:
- Image and disks under `~/.local/share/linuxforge/vm/` (outside the repo, git-ignored patterns as defence in depth); image SHA-256 verified against the vendor CHECKSUM file; a qcow2 overlay keeps the base image pristine (reset = delete overlay).
- `-nic user,hostfwd=tcp:127.0.0.1:2222-:22`: QEMU user networking — **no bridges, taps, routes or firewall changes on the host**; the VM cannot be reached from the LAN.
- 2 vCPU, 3 GiB RAM; three extra 1 GiB qcow2 disks for partitioning, LVM, RAID1 and LUKS (EXP-021…026) — these are virtual disks inside the guest, never host block devices.
- cloud-init seed (cloud-localds) with a lab-only SSH key generated into the VM directory; no passwords.
- Guest-internal networking labs (EXP-027, 030–032, 036, 055) use guest namespaces/bridges only.
- Exact Rocky major version and image URL are confirmed at download time (not verifiable offline in Phase 0).

Without KVM, TCG emulation works but is ~10–20× slower; acceptable only for SELinux/firewalld checks.

## 7. SELinux and Firewalld
Kernel built with SELinux (`CONFIG_SECURITY_SELINUX=y`), but `selinuxfs` is **not mounted**; status `disabled`,
mode `not-applicable`. Probe revision 1 wrongly reported "selinuxfs mounted" because the empty mount-point directory
exists (defect PH0-DEF-001, fixed; regression test 24/24). SELinux and Firewalld work happens only in the Rocky VM
(SEC-006…016, EXP-049…052). Containers are never used as evidence of host SELinux enforcement (SAFE-16).

## 8. Readiness verdict by environment class
| Class | Meaning | Readiness |
|---|---|---|
| A Native safe | Read-only inspection + project-owned workspace | **READY** |
| B Docker-isolated | Labeled project containers | **READY PENDING APPROVAL** (rootless setup or group decision) |
| C Disposable VM | Rocky VM under QEMU/KVM | **BLOCKED** until `/dev/kvm` access fixed + image download approved (not on Day 1–2 critical path) |
| D Guided demonstration | Documented manual procedure + captured output | READY |
| E Case study | Documentation | READY |

## 9. Phase 0 closure update — 2026-12-08 (afternoon)
Record: `docs/phase0/closure_verification_2026-12-08.txt` (agent session, redacted). Earlier sections above are
kept as written for history; where they conflict, this section is current.

| Item | Owner-reported | Reproduced by agent session | Status |
|---|---|---|---|
| Rootless Docker | Installed; context `rootless`; hello-world/alpine PASS without sudo; limits smoke test 134217728 / `50000 100000` / 64, loopback only | Context `rootless` selected (endpoint `unix:///run/user/1000/docker.sock`, `DOCKER_HOST` unset); client/server 29.1.3; security options `seccomp, rootless, cgroupns`; cgroup v2 / systemd driver; storage overlayfs; Compose 2.40.3; user `docker.service` active+enabled; linger yes; user **not** in group `docker`; delegation `cpu memory pids` | **Usable (PCR-04 approved)**. Workload enforcement not yet proven |
| Unsupported Docker features | io.max bandwidth/IOPS throttling unsupported | Daemon warnings: no cpuset, no io.weight, no io.max (rbps/wbps/riops/wiops) | **Limitation**: no disk I/O throttling, no CPU pinning; never claimed |
| Rootless persistence across WSL restart | Unverified | Not tested (no WSL restart while other sessions may run) | OPEN (R-25) |
| Rootful daemon | Retained, works with sudo | Not used by LinuxForge; socket not accessible to the user | Retained by owner decision |
| `/dev/kvm` | Corrected with `sudo chgrp kvm /dev/kvm`; paused QEMU/KVM init (exit 124 under `timeout`) PASS | `root:kvm 0660`; `open(O_RDWR)` OK; QEMU 10.2.1; nested=1 | **Accessible now**; persistence unverified (R-03) |
| KVM ownership cause | Became `root:sgx` after a WSL restart | Vendor tmpfiles (`z /dev/kvm 0660 - kvm -`) and udev (`GROUP="kvm"`) both say `kvm`; `sgx`=993, `kvm`=991; journal has no record of what assigned gid 993 at the 05:44 boot | Root cause **undetermined** (proposal §10) |
| Guest boot | — | See Day 1 report (VM provisioning) | — |

## 10. Proposed persistent `/dev/kvm` correction (NOT applied — needs separate approval)
Narrow: touches only `/dev/kvm`, only when its group is wrong, never widens the mode.
```ini
# /etc/systemd/system/linuxforge-kvm-group.service
[Unit]
Description=Ensure /dev/kvm belongs to group kvm (LinuxForge)
After=systemd-udevd.service systemd-tmpfiles-setup-dev.service
ConditionPathExists=/dev/kvm

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'test "$(stat -c %%G /dev/kvm)" = kvm || chgrp kvm /dev/kvm'
ExecStart=/bin/chmod 0660 /dev/kvm

[Install]
WantedBy=multi-user.target
```
Install: `sudo systemctl daemon-reload && sudo systemctl enable --now linuxforge-kvm-group.service`.
Rollback: `sudo systemctl disable --now linuxforge-kvm-group.service && sudo rm /etc/systemd/system/linuxforge-kvm-group.service && sudo systemctl daemon-reload`.
First, recommended: after the next natural WSL restart run `stat -c '%G' /dev/kvm` to confirm the fault recurs; if it does not, no persistent change is needed. No udev rule change is proposed.

## 11. Day 1 qualification update — 2026-12-08 (evening)
Sections above are kept as written; where they conflict, this section is current.

| Class | Readiness after Day 1 | Evidence |
|---|---|---|
| A Native safe | **VERIFIED**: EXP-001, EXP-002 (read-only) and EXP-009 (owned workspace) PASS with verified evidence from a clean wheel install | `docs/day1/clean_install_demo_2026-12-08_r3.txt` |
| B Docker-isolated (rootless) | **READY, backend foundation verified**: rootless context enforced (endpoint must be `unix:///run/user/<uid>/docker.sock`, daemon must report `name=rootless`); labelled hardened containers; enforcement *observed* for memory (OOM kill, exit 137), pids (fork refused at `pids.max`=8), CPU (`cpu.max` 25000/100000, throttled, <1 s CPU in a 2 s busy loop), `--network none` (loopback only) and read-only rootfs. No Docker experiment yet (Day 2+). Block-I/O limits and cpuset unsupported (R-24) | `tests/docker/test_docker_enforcement.py`, `tests/docker/test_docker_smoke.py` (8 passed) |
| C Disposable VM | **READY**: Rocky Linux 9.9 guest boots under KVM (2 vCPU, 3 GiB), SSH via 127.0.0.1:2222 with a per-instance key, SELinux enforcing (targeted), firewalld active, three blank 1 GiB data disks (serials LFDATA1-3), lvm2/mdadm/cryptsetup/parted/xfsprogs present, clean poweroff. No storage operation performed | `docs/day1/rocky_vm_qualification_2026-12-08.txt`, `scripts/vm_rocky_qualify.sh` |
| D Guided / E Case study | READY (unchanged) | — |

VM instance state: `~/.local/share/linuxforge/vm/rocky9-lab/` is kept (powered off) for Day 2+ reuse; it can be
rebuilt with `scripts/vm_rocky_qualify.sh destroy && ... all`. The base image stays read-only and unmodified.

Still unverified: persistence of `/dev/kvm` group `kvm` and of the rootless Docker user service across a WSL
restart (R-03, R-25; not tested because other sessions may be running); hosted CI (not run, push not approved).
