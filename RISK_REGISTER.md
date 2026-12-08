# LinuxForge 1.0 — Risk Register

Scale: likelihood (L) and impact (I) 1–3; score = L×I. Owner: **O** project owner, **C** Claude Code, **X** Codex.
Review at every daily gate; closed risks stay listed with their closing evidence.

| ID | Risk | L | I | Score | Mitigation / contingency | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-01 | Docker API not accessible to the user (installed, user not in `docker` group) blocks class B, G3, FLT-01/10 | 1 | 3 | 3 | Rootless Docker installed by owner and approved (PCR-04); reproduced from agent session 2026-12-08. Residual: workload enforcement unproven | O | MITIGATED |
| R-02 | Seven-day scope too large (60 experiments, 25 scripts, 8 services, 10 faults, 8 benchmarks, report, slides) | 3 | 3 | 9 | Minimum set defined and VM-free; descope ladder (`MASTER_EXECUTION_PLAN.md` §4); parametrised handlers (AR-2); freeze Day 5 | C | OPEN |
| R-03 | `/dev/kvm` owned by group `sgx`, not `kvm` → KVM unusable; class C blocked | 2 | 2 | 4 | Owner ran `chgrp kvm /dev/kvm` (2026-12-08); access verified. Cause undetermined; may recur after WSL restart. Persistent oneshot unit proposed (`ENVIRONMENT_READINESS.md` §10), needs approval | O | MITIGATED (non-persistent) |
| R-04 | SELinux not active on WSL; Lab 11 cannot be verified on the host | 3 | 2 | 6 | Rocky 9 VM: guest boot verified with SELinux **enabled, targeted, enforcing** (Day 1, `docs/day1/rocky_vm_qualification_2026-12-08.txt`). Host SELinux is still reported disabled, never equated with guest enforcement (SAFE-16) | C | MITIGATED (VM path verified; experiments Day 4) |
| R-05 | Docker group membership is root-equivalent (if chosen) | 1 | 3 | 3 | Rootless chosen (A3); group membership explicitly not approved. Never mount docker.sock (SAFE-03) | O | CLOSED (avoided) |
| R-06 | User systemd manager failure recurs (seen 2026-12-06: EBUSY, stale processes) → breaks rootless Docker | 2 | 2 | 4 | `doctor` checks `user@<uid>.service`; fallback: WSL restart (owner action) or group-based Docker | C | MONITOR |
| R-07 | Legacy services or DHCP leak beyond the lab (home/campus network) | 1 | 3 | 3 | `internal: true` networks, 127.0.0.1-only ports, isolation tests; DHCP only in VM or internal network (PCR-02) | C | OPEN |
| R-08 | Benchmark noise on WSL (Hyper-V scheduling, clock adjustments seen 2026-12-08) | 3 | 1 | 3 | Monotonic clocks, 3 warm-ups + 30 trials, median/P95, stated environment, no extrapolation | C | OPEN |
| R-09 | Fabricated or inflated results (tests, CI, coverage, benchmarks) | 1 | 3 | 3 | Counts only from tool output; evidence checksums; Codex audit at G7; status vocabulary | C/X | OPEN |
| R-10 | Personal data in tracked files (hostname contains a personal name; IP/MAC) | 2 | 2 | 4 | Redaction filter + test; pre-commit grep check; original raw probe git-ignored | C | MITIGATED (Phase 0) |
| R-11 | Network needed for pip/image/VM downloads; demo may be offline | 2 | 2 | 4 | Pin and pre-pull images; cache wheels; `doctor` reports BLOCKED; rehearse offline (REL-16) | C | OPEN |
| R-12 | Lab container images unavailable or changed upstream | 2 | 2 | 4 | Pin by digest after first pull; minimal Dockerfiles on one base image | C | OPEN |
| R-13 | Unsafe test command damages host (e.g. wrong path in cleanup) | 1 | 3 | 3 | Implemented and tested Day 1: flat dir-fd workspace with `O_NOFOLLOW`/`O_PATH`, ledger-only deletion, dangerous-target guard, label-scoped Docker cleanup, no prune (NEG-03/04/05/06 verified) | C | MITIGATED |
| R-14 | Interrupted runs leave containers or files behind | 2 | 2 | 4 | Implemented and tested Day 1: cleanup in `finally` with signals deferred, process-group ledger, workspace teardown, `linuxforge cleanup` for marker/label-owned leftovers; interrupt test passes. SIGKILL of LinuxForge itself still leaves the marked workspace for `cleanup` | C | MITIGATED |
| R-15 | GitHub Actions results (A15) need a push; push not authorised | 2 | 2 | 4 | Local `make ci` mirrors CI; request push approval at G6; report CI as "not run" if refused | O | OPEN |
| R-16 | Kubernetes has no local cluster tool | 3 | 1 | 3 | Manifests + guided demonstration (EXP-057 stays STR) | C | ACCEPTED |
| R-17 | Python 3.14 is new; dependency regressions | 1 | 2 | 2 | Validated 3.12/3.13/3.14 in Phase 0; Day 1 package tested on 3.12.16/3.13.18/3.14.4 (R-28 closed); CI matrix 3.12/3.13/3.14 written but NOT RUN; see R-28 | C | MITIGATED (partially) |
| R-18 | Project placed on `/mnt/c` (9p) would break permission/ACL semantics | 1 | 2 | 2 | Project lives on ext4; `doctor` warns if workspace is on 9p/drvfs | C | MITIGATED |
| R-19 | Concurrent edits by Claude and Codex | 2 | 2 | 4 | File ownership rules (`CONTRIBUTING.md`); Codex writes only `reviews/` | C/X | OPEN |
| R-20 | MDP team assumption (2–3 students) vs. effort actually available | 2 | 2 | 4 | Academic deliverables (A19/A20) are not release blockers; prioritised after A01–A18 | O | OPEN |
| R-21 | `tc netem` in rootless containers needs host `sch_netem` loaded | 2 | 1 | 2 | Only FLT-08 (stretch); request `modprobe` approval or descope | O | OPEN |
| R-22 | Rootful Docker daemon installed and running though unused → extra attack surface | 1 | 2 | 2 | Owner may disable `docker.service`/`docker.socket` if rootless is adopted (optional) | O | OPEN |
| R-23 | Ambiguous requirement splits (FS/NET/SEC/EVD IDs) disputed later | 2 | 1 | 2 | Splits documented in `REQUIREMENTS_MATRIX.md`; Codex review at G3 | X | OPEN |
| R-24 | Rootless daemon lacks io.max / io.weight / cpuset: disk I/O throttling and CPU pinning unavailable | 3 | 1 | 3 | Never claim I/O limits; FLT-05 uses tiny tmpfs size limits instead; documented limitation | C | ACCEPTED |
| R-25 | Rootless Docker (user service + linger) may not come back after a full WSL restart | 2 | 2 | 4 | `doctor` reports daemon reachability every run; verify after the next natural WSL restart | O | OPEN |
| R-26 | Agent session environment differs from owner's terminal (groups, env vars, Docker context) | 2 | 2 | 4 | All capabilities re-probed from the agent session; `doctor` reports what the running process can actually do | C | MONITOR |
| R-27 | Rocky GenericCloud guest not booted by SeaBIOS (virtio disk skipped, "No bootable device") | 1 | 2 | 2 | Root disk attached with `bootindex=0` and `-boot strict=on` (D1-DEF-002); boot verified in 44 s | C | MITIGATED |
| R-28 | `requirements.lock` pins were validated only on CPython 3.14.4; some dev pins may not resolve on 3.12/3.13 | 2 | 1 | 2 | Lock + wheel installed and tested on 3.12.16, 3.13.18, 3.14.4 (`docs/day1/python_compat_2026-12-08.txt`) | C | CLOSED 2026-12-08 |
| R-29 | VM guest provisioning downloads packages from Rocky mirrors (lvm2, cryptsetup, firewalld): needs network, versions drift | 2 | 1 | 2 | Versions recorded in the qualification record; instance kept for reuse; rebuilds re-record versions | C | OPEN |

## Closed / resolved
| ID | Risk | Resolution | Evidence |
|---|---|---|---|
| R-C1 | SELinux probe false positive (PH0-DEF-001) misreports host security state | Fixed; six-fact detection; regression test | `docs/phase0/test_env_probe_output.txt` (24/24) |
| R-C2 | Docker packages conflict with existing packages | None installed at check time; owner installed docker.io cleanly | `readiness_probe.txt`, `readiness_probe_2026-12-08.txt` |
| R-C3 | systemd degraded state | Resolved after WSL restart (2026-12-08); tracked as R-06 for recurrence | `environment_probe_2026-12-08.txt` |
