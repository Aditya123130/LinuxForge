# LinuxForge 1.0 — Phase 0 Final Report

Date: 2026-12-08 · Workspace: Ubuntu (WSL2) `~/projects/LinuxForge` · Author: Claude Code (implementation agent)
Phase 0 sessions: 2026-12-06 (inspection, probe fix, dependency validation, git setup, matrices) and 2026-12-08
(re-probe after owner's installs, documentation).

## Decision: **CONDITIONAL GO for Day 1**
Day 1 (core package, CLI, schema, registry, safe executor, lifecycle, native backend, evidence, G1) has **no
blocker**: it needs no sudo, no Docker access and no VM, and its dependencies are validated on Python 3.12–3.14.

Conditions:
1. **C1 — before Day 1:** owner approves this Phase 0 gate and the baseline commit (§9, A1–A2).
2. **C2 — before end of Day 2:** Docker access mode decided and set up (§9, A3), otherwise G3 (Day 3) and the mandatory faults FLT-01/10 are blocked.
3. **C3 — non-blocking:** KVM device fix and Rocky image (§9, A4–A5) for class C target/stretch work; without them those items are reported DEMONSTRATED or BLOCKED, never VERIFIED.

Why not GO: two of the three MDP backends (Docker, VM) are not yet usable by the project user. Why not NO-GO: no
safety, functionality or reproducibility blocker exists for the minimum release scope, which was deliberately
defined to be VM-free.

## 1. Deliverable inventory
| # | Deliverable | State |
|---|---|---|
| 1 | `CLAUDE.md` | Complete (rules + engineering handover) |
| 2 | `README.md` | Complete (planning status, document index) |
| 3 | `PROJECT_CHARTER.md` | Complete |
| 4 | `MASTER_EXECUTION_PLAN.md` | Complete (schedule, mapping, critical path, descope ladder) |
| 5 | `REQUIREMENTS_MATRIX.md` + `.csv` | Complete, generated, 409 requirements |
| 6 | `SYLLABUS_TRACEABILITY_MATRIX.md` + `.csv` | Complete, generated, 190 rows |
| 7 | `ARCHITECTURE.md` | Complete (review, 12 ADRs, 4 PCRs) |
| 8 | `ENVIRONMENT_READINESS.md` | Complete (re-probed 2026-12-08) |
| 9 | `RISK_REGISTER.md` | Complete (23 open/monitored, 3 closed) |
| 10 | `ACCEPTANCE_CRITERIA.md` | Complete |
| 11 | `SAFETY_BOUNDARIES.md` | Complete |
| 12 | `TEST_STRATEGY.md` | Complete |
| 13 | `docs/history/development/DAY_01_EXECUTION_PLAN.md` | Complete |
| 14 | `PROGRESS_TRACKER.md` | Complete (gate ledger) |
| 15 | `PHASE_0_FINAL_REPORT.md` | This file |
| + | `CONTRIBUTING.md` | Version-control strategy and agent ownership |
| + | `.gitignore`, `LICENSE` | Apache-2.0 canonical text (SHA-256 `cfc7749b…3d30`) |
| + | `docs/phase0/` | Probes (`env_probe.sh` rev 2, `readiness_probe.sh` rev 2), regression test, matrix generator, evidence files, `SHA256SUMS`, `README.md` |

## 2. Requirement extraction summary
Both PDFs were read completely (MDP 24 pages, SYL 6 pages; text and tables extracted with pdfplumber in a throwaway
scratchpad venv). 409 requirements in 25 categories: 318 MIN, 57 TGT, 34 STR. All fixed targets retained:

| Target | Count | Check |
|---|---|---|
| Engineering subsystems | 12 (S01–S12; S10 label inferred) | generator-enforced |
| Experiment definitions | 60 (A 23 · B 19 · C 18; MIN 32 · TGT 15 · STR 13) | generator-enforced |
| VM-dependent experiments | 18: EXP-021–027, 030, 031, 032, 036, 049–052, 055, 056, 057 | generator-enforced |
| Bash scripts | 25 (15 MIN covering all LAB10 a–i) | generator-enforced |
| Fault scenarios | 10 (MIN: FLT-01, 02, 06, 07, 10) | generator-enforced |
| Benchmark campaigns | 8 (MIN: BENCH-01, 03, 06 — no Docker needed) | generator-enforced |
| Release acceptance gates | 20 (A01–A18 blockers) | generator-enforced |
| Daily gates | 7 | generator-enforced |
| Syllabus units / practical categories | 6 / 13 | generator-enforced |

Interpretations made (flagged, not silent): ID splits for FS/NET/SEC/EVD ranges; inferred S10; additional ID families
for implicit plan text. No requirement removed or weakened. Source inconsistencies recorded: LO1–LO6 vs five listed
outcomes; "KVM and XE" read as Xen; Red Hat listed under Debian-based installation; MDP's own deliverable names differ
from the Phase 0 list (mapping in `MASTER_EXECUTION_PLAN.md` §1).

## 3. Syllabus coverage (planned, not achieved)
190 rows: 122 IMPL · 17 DEMO · 41 CASE · 10 REF. By environment: A 50 · B 39 · C 40 · D 10 · E 41.

| Area | Rows | Planned coverage |
|---|---|---|
| U1 Open source | 7 | 1 IMPL (package inventory), 6 CASE |
| U2 Installation/architecture/commands | 18 | 12 IMPL, 5 DEMO (Kali, Red Hat, nano, vi, GUI editors), 1 CASE |
| U3 Network and servers | 19 | 18 IMPL, 1 DEMO (PuTTY) |
| U4 Bash | 21 | 20 IMPL, 1 DEMO (rpm) |
| U5 Security/virtualization | 18 | 13 IMPL (12 need VM), 1 DEMO (KVM), 4 CASE |
| U6 Advanced OS (case studies by syllabus definition) | 25 | 1 IMPL (Docker), 1 DEMO (Kubernetes), 23 CASE |
| LAB01–LAB13 | 62 | LAB01 all DEMO (installation); LAB04 and LAB11 need the VM; LAB13 CASE |
| Course projects, term work, outcomes | 20 | Optional/reference |

Every `actual_status` is `NOT_STARTED`.

## 4. Corrected environment assessment
| Area | 2026-12-06 | 2026-12-08 | Day 1 impact |
|---|---|---|---|
| OS / kernel | Ubuntu 26.04.1, WSL2 6.18 | same | none |
| Python | 3.14.4; deps validated on 3.12/3.13/3.14 | same | ready |
| systemd | `degraded` (user@1000 failed, EBUSY, stale processes) | `running` after WSL restart | none; recurrence = R-06 |
| SELinux | probe rev 1 wrongly said "mounted" | rev 2: kernel yes, fs not mounted, **disabled** | none; VM needed for Lab 11 |
| Docker | absent | **installed** (docker.io 29.1.3, compose 2.40.3), daemon active; user **not** in `docker` → API denied | none for G1; blocker by Day 2 |
| Rootless Docker | infeasible (user manager failed) | **feasible** (user manager active, delegation `cpu memory pids`); needs uidmap, rootlesskit, slirp4netns | decision needed |
| KVM | device `root:kvm`, user not in `kvm` | user in `kvm`, but device now `root:sgx` → **still not openable** | none for Day 1 |
| QEMU | absent | installed 10.2.1 + cloud-image-utils | VM path ready after KVM fix |

Defect found and fixed in Phase 0: **PH0-DEF-001** (SELinux false positive), regression test 24/24 PASS; probe
revision 1 output preserved unmodified.

## 5. Dependency installation plan
| Layer | Plan | Privilege |
|---|---|---|
| Python | Already in `.venv/`; Day 1 writes `pyproject.toml` (`>=3.12`, lower bounds from validated versions) and `requirements.lock` (`pip freeze` of the tested venv) | none |
| ShellCheck | `shellcheck-py` in `.venv` | none |
| Lab tooling (dig, setfacl, sshd, iperf3, apache, mariadb, samba, vsftpd, tftpd, squid, postfix, telnetd, dnsmasq) | Inside lab container images only; never on the host | none (container build) |
| Docker access | Option A rootless (recommended) or option B group — §9 A3 | sudo (owner) |
| KVM / VM | §9 A4, A5 | sudo (owner) + download |
| kubectl/kind | Not planned (EXP-057 guided) | — |

## 6. VM execution strategy
One disposable Rocky Linux GenericCloud VM under QEMU/KVM in WSL, user-mode networking (`hostfwd` to 127.0.0.1
only, no host bridges/taps/routes), 2 vCPU / 3 GiB, base image verified by SHA-256 and kept pristine behind a qcow2
overlay, three 1 GiB extra virtual disks for storage labs, cloud-init seed with a lab-only SSH key, all files under
`~/.local/share/linuxforge/vm/`. Covers the 18 class C experiments, SELinux (SEC-006…011), Firewalld (SEC-012…016),
rpm/dnf, and the storage practical (LAB04). Full detail: `ENVIRONMENT_READINESS.md` §6. Fallback without KVM: TCG
(slow) or guided demonstrations, reported as DEMONSTRATED/BLOCKED.

## 7. Phase 0 actions log (what the agent did and did not do)
Did: read-only probes; created `.venv` and installed validated Python packages into it; created scratchpad-only
interpreters (3.12/3.13) for range testing; fixed and tested the probe; `git init -b main`; `git remote add origin`;
wrote `.gitignore`, `LICENSE` and the documents. **Incident:** uv created a `~/.local/bin/python3.13` symlink outside
the scratchpad on 2026-12-06; the agent removed that one symlink immediately; the pre-existing `python3.12` symlink
(another project's) was not touched.
Did not: run sudo; install system packages; change groups, services, udev, network or disks; access other projects
or WSL distributions; commit; push; tag; change repository visibility. The Docker/QEMU installs and `kvm` group
change observed on 2026-12-08 were performed by the owner.

## 8. Seven-day schedule (summary; detail in `MASTER_EXECUTION_PLAN.md`)
| Day | Focus | Gate |
|---|---|---|
| 1 | Core, CLI, schema, registry, executor, lifecycle, native backend, evidence | G1 install/list/run/verify |
| 2 | System, filesystem, process, Bash scripts, history, storage guard | G2 |
| 3 | Isolated Docker lab, DNS, SSH, Apache, LAMP+TLS, sharing services | G3 |
| 4 | Fault + recovery engine, 5 mandatory faults, security (VM if available) | G4 |
| 5 | Resource limits, case studies, benchmarks, HTML report — **freeze** | G5 |
| 6 | Negative/security/regression tests, clean install, CI, fixes | G6 |
| 7 | Codex review, packaging, evidence audit, report, slides, demo, decision | G7 |

## 9. Exact actions requiring the owner's authorization
None of these has been executed by the agent. Run them yourself, or explicitly instruct the agent to run a listed
non-sudo step.

**A1 — Approve Phase 0 gate** (start Day 1).

**A2 — Baseline commit (local only, no push).** Identity is already set in the repository config.
```bash
cd ~/projects/LinuxForge && git add -A && git status --short && git commit -m "docs: Phase 0 baseline"
```

**A3 — Docker access mode (choose one; needed by end of Day 2).**
Option A, rootless (recommended, PCR-04):
```bash
sudo apt-get install --no-install-recommends uidmap rootlesskit slirp4netns
```
```bash
/usr/share/docker.io/contrib/dockerd-rootless-setuptool.sh install
```
```bash
docker context use rootless && docker info --format '{{.SecurityOptions}}'
```
The second command runs **as your user without sudo**. It creates a user service (`systemctl --user`) and a
`rootless` Docker context, and needs no `--force` (it only aborts if the rootful socket is writable by you, which it
is not). Optional hardening, if nothing else uses the rootful daemon: `sudo systemctl disable --now docker.service docker.socket`.

Option B, rootful with group (root-equivalent, see `ENVIRONMENT_READINESS.md` §4):
```bash
sudo usermod -aG docker "$USER"
```
Then restart the WSL session (`wsl --terminate Ubuntu` from Windows, which stops only this distribution).

**A4 — KVM device group fix**, then re-verify after the next WSL restart:
```bash
sudo udevadm trigger --action=add --sysname-match=kvm && ls -l /dev/kvm
```
If the group is still not `kvm`, the non-persistent alternative is `sudo chgrp kvm /dev/kvm` (repeat after each WSL restart).

**A5 — Rocky Linux VM image download** (~1–2 GB from `dl.rockylinux.org`, checksum-verified) into
`~/.local/share/linuxforge/vm/`. Needed only for class C work (target/stretch).

**A6 — Plan change proposals** PCR-01…04 (`ARCHITECTURE.md` §6): approve, reject or defer each.

**Later (not now):** first push to GitHub (needed for real CI results, A15); `sudo modprobe sch_netem` (FLT-08,
stretch only); `v1.0.0` tag and any publication at G7.

## 10. Unresolved blockers
| ID | Blocker | Blocks | Resolution |
|---|---|---|---|
| B-1 | Docker API not accessible to the user | Class B experiments, G3, FLT-01/10, A04–A06 | A3 |
| B-2 | `/dev/kvm` owned by `sgx` | Class C (VERIFIED status for 18 experiments, Lab 04/11) | A4 + A5 |
| B-3 | No GitHub push authorised | A15 CI evidence | Decide at G6 |
| B-4 | Phase 0 approval and baseline commit | Day 1 start | A1, A2 |

## 11. Top risks (full list: `RISK_REGISTER.md`)
R-01 Docker access (9) · R-02 scope vs. seven days (9) · R-03 KVM device group (6) · R-04 SELinux only in VM (6) ·
R-05 docker group root-equivalence (6).

## 12. Formal closure — 2026-12-08
**Phase 0 decision: CLOSED. CONDITIONAL GO accepted by the owner (A1).** Owner authorizations recorded:
A1 Phase 0 accepted · A2 baseline commit · A3 rootless Docker (no `docker` group) · A4 KVM corrected by owner;
persistent udev changes need separate approval · A5 Rocky Linux 9 GenericCloud lab · A6 PCR-04 approved subject
to capability verification; PCR-01/02/03 unchanged (pending review) · A7 Day 1 · A8 local commits · **A9 push /
publication NOT approved.**

Concise closure verification (`docs/phase0/closure_verification_2026-12-08.txt`):

| Check | Result |
|---|---|
| 15 Phase 0 documents + `CONTRIBUTING.md` | present |
| Governing PDFs vs `pdf_checksums.sha256` | OK (both) |
| `docs/phase0/SHA256SUMS` (pre-closure evidence) | all OK |
| Generator `--check`; requirements 409 (MIN 318 / TGT 57 / STR 34); 190 trace rows (IMPL 122 / DEMO 17 / CASE 41 / REF 10); experiments A 23 / B 19 / C 18 | OK, matches inherited counts |
| Probe regression test / ShellCheck | 24/24 PASS / clean |
| `.gitignore` excludes PDFs, Zone.Identifier, `.venv`, raw probe | verified (`git check-ignore -v`) |
| LICENSE | canonical Apache-2.0 hash |
| Repository identity | origin `Aditya123130/LinuxForge`, branch `main`, local noreply identity |
| Rootless Docker from agent session | reachable, rootless security option, cgroup v2 — blocker **B-1 closed** for access; workload enforcement still to prove |
| KVM from agent session | `/dev/kvm` `root:kvm`, opens O_RDWR — blocker **B-2 closed for current boot**; persistence open (R-03) |

Remaining open obligations (not closed by smoke tests): container workload enforcement, Rocky guest boot and guest
capabilities, rootless and `/dev/kvm` persistence across WSL restart, hosted CI (A9 not approved).
