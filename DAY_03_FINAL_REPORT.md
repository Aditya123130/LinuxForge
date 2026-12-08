# LinuxForge 1.0 — Day 3 Final Report (gate G3)

Date: 2026-12-08 · Branch: `day3/lab` · Gate record: `docs/day3/g3_verification_2026-12-08.txt`.

All review statements in this report come from a separate **internal self-review pass** by Claude Code, the sole engineering agent (owner decision A10). They are not an independent or external review.

## 1. Executive summary

**G3: PASS.** Every G3 condition from `ACCEPTANCE_CRITERIA.md` holds. `scripts/g3_verify.sh` re-executed them on the clean commit `1315544` and exited 0 (17 checks, all PASS):

| G3 condition | Result | Proof |
|---|---|---|
| `linuxforge lab up` succeeds twice from a clean state | Two CLI cycles, each starting with 0 lab containers, 0 lab networks and no state directory | Gate record §3.1 and §3.2; `tests/docker/test_default_lab.py` |
| EXP-033, 034 and 035 VERIFIED | EXP-033 (SSH), EXP-034 (Apache HTTP/HTTPS) and EXP-035 (HTTPS body + certificate verified against the lab CA + DB query) PASS. EXP-028 and EXP-029 also PASS | Suite run `20261208T114013Z-24a8159a`, 5/5 bundles pass `verify-evidence` |
| No lab port bound outside 127.0.0.1 (test) | Every published port (web 8080, web 8443, ssh 2222) has HostIp 127.0.0.1; db and dns publish nothing | `tests/security/test_lab_compose.py` (static), `tests/docker/test_default_lab.py` (runtime), gate record |
| `lab down` leaves no labelled resource | After each cycle: 0 containers, 0 networks with `io.linuxforge.lab=default`, and the state directory is gone | Gate record "after:" lines, `final_no_residue` |

**Not done and not claimed:**

- The target services EXP-037…042 (Samba, FTP, TFTP, Squid, SMTP, TELNET) are **not implemented**. The descope ladder in `MASTER_EXECUTION_PLAN.md` §4 applies. SAFE-06 and SVC-05…08 stay NOT_STARTED.
- Class C networking (EXP-027, 030, 031, 032, 036: IP configuration, DHCP, bridge, forwarding, NFS) stays in the VM or guided. Nothing was run.
- The Day 2 carry-over, package install/remove in a networked disposable container (U4-15), was **not done** and carries to Day 4.
- Bandwidth and latency measurement (NET-016) and tc netem (NET-017/018) were not started.
- Nothing was pushed, tagged or published. Hosted CI has **not run**.

## 2. What was built

| Area | Files | Notes |
|---|---|---|
| Lab images | `laboratories/docker/lab-{web,db,dns,ssh,client}/`, `make lab-images` | Built locally in the rootless daemon from the pinned digest `alpine@sha256:69447917…78bc` with exact apk versions: apache2 2.4.71, php85 8.5.13, mariadb 11.8.10, dnsmasq 2.93, openssh-server 10.6_p2, bind-tools 9.20.30. Never pulled at run time |
| Compose lab | `laboratories/compose.yaml` (packaged in the wheel) | Project `linuxforge`. Every service has `cap_drop: ALL` plus a minimal `cap_add`, no-new-privileges, init, and memory/pids/cpu limits; no mounts, devices or host namespaces; LinuxForge labels. The `frontend` bridge carries the published ports; `backend` is `internal: true` |
| Lab package | `src/linuxforge/lab/{plan,pki,clients,environment}.py` | **plan:** subnets from `10.213.N.0/24`, checked against host routes and every Docker network; ports chosen by test-binding 127.0.0.1. **pki:** per-lab EC P-256 CA and server certificate (7 days), ed25519 SSH host and client keys, DB password; files mode 0600 in a 0700 directory. **clients:** HTTPS trusting only the lab CA with host-name checking; `ssh -F /dev/null`, BatchMode, pinned known_hosts. **environment:** up/down/status |
| CLI | `linuxforge lab up | down | status` (`--json`) | `up` tears the lab down again on any failure. `down` verifies by label and removes only a state directory carrying the LinuxForge marker |
| Capability | `lab_running` (doctor and experiment `requires`) | Probed read-only |
| Operations | `operations/lab_services.py` (12) | 10 read-only probes: status, https/http GET, SSH with a constant-command enum, DNS forward/reverse, TCP check from the internal-only client, client addresses/routes, registry list/runs. 2 `lab`-class registry writes; the register step is undone by a cleanup step. The closed registry now has 79 operations |
| Experiments | `experiments/network/EXP-028, 029, 033.yaml`, `experiments/services/EXP-034, 035.yaml` | Suites `network`, `services` and `day3` |
| Gate script | `scripts/g3_verify.sh` | Isolated `XDG_STATE_HOME`; refuses to start if a lab is already up; tears down only a lab it started |

**How credentials reach the containers.** They are copied into the *created* containers as a tar stream whose headers set uid/gid 0 and mode 0600 (`docker cp -`). A plain `docker cp` keeps host uid 1000, which the capability-less container root cannot read. Nothing is bind-mounted.

## 3. Experiment verification (gate suite run `20261208T114013Z-24a8159a`, lab `20261208T113959Z-0a0574e7`)

| Experiment | What it proves | Result |
|---|---|---|
| EXP-028 TCP/IP connectivity | Client address is the planned one, inside the backend subnet, with **no default route**. db:3306, web:8080/8443, ssh:2222 and dns:53 are reachable. A closed port is refused, and TEST-NET-1 192.0.2.1 is unreachable (no egress). Every published port is on 127.0.0.1 | PASS (14 assertions) |
| EXP-029 DNS resolution | A records equal the plan. The www CNAME resolves to web. The PTR for the web address names web. An unknown lab name gives NXDOMAIN; `example.com` gives REFUSED (no forwarding) | PASS (11) |
| EXP-033 SSH | Key login as `lflab`; `id`, `uname` and os-release over SSH. Password authentication is refused (`permission_denied`). A client without the pinned host key refuses to connect (`host_key_verification_failed`, exit 255) | PASS (10) |
| EXP-034 Apache HTTP | HTTP and HTTPS bodies; TLS 1.3. The certificate CN and SAN are `web.lab.linuxforge.test`, issued by the per-lab CA. A client trusting only the **system store rejects** the certificate. `*.inc` gives 403 and an unknown path gives 404 | PASS (15) |
| EXP-035 LAMP over HTTPS | Registry: 8 seeded rows from MariaDB 11.8.10, a category filter (3 rows), and an injection-shaped filter rejected with 400. This run is registered (201) and queried back. DB not published. Cleanup deletes the registration | PASS (16); cleanup verified |

A leak scan of the 5 bundles found no private key, certificate PEM, DB password value, hostname or username. Evidence records the paths of the lab key and known_hosts (redacted to `<user>`) but never their contents.

**Wheel check.** The wheel, installed in a fresh venv, brought the lab up from outside the repository, ran EXP-034 (PASS) and took the lab down, with nothing left behind.

## 4. Tests and quality gates (executed locally, 2026-12-08)

| Gate | Result |
|---|---|
| `make check` on the gate commit (ruff, ruff format, mypy --strict, ShellCheck + `bash -n`, matrices `--check`, pytest + branch coverage, `git diff --check`) | exit 0. **655 collected / 655 passed / 0 failed / 0 skipped**. Coverage 88% |
| Cases per marker (some cases carry more than one marker) | unit 311, integration 199, security 178, docker 34, cli 34, regression 9 |
| Docker tests | Run against the real rootless daemon, not skipped. They include the default-lab up/down-twice test and the cleanup-isolation regression |
| New Day 3 tests | `tests/security/test_lab_compose.py` (26), `tests/unit/test_lab_package.py` (34), `tests/docker/test_default_lab.py` (2), and allowlist/registry updates |
| Hosted CI | **NOT RUN** (push not authorized) |

The two pytest `ResourceWarning`s in the gate run came from test code: `tests/unit/test_history_suites.py` opened sqlite connections without closing them. They were fixed after the gate. The suite then passes with `-W error::ResourceWarning`.

## 5. Safety

- **Rootless context only.** No sudo, no rootful daemon, no `docker` group.
- **No host changes.** No change to host network, firewall, routing, accounts or services. The lab networks are Docker-managed bridges inside rootless Docker's own network namespace.
- **Network exposure.** Published ports are bound to 127.0.0.1 only. The DB, DNS and the client sit on the internal backend network with no egress. The lab resolver answers only `lab.linuxforge.test` and forwards nothing.
- **TLS verification is never disabled.** The lab CA is the only trust anchor. The `trust: system` probe exists only to show rejection.
- **SSH ignores user settings.** The client never reads the user's `~/.ssh/config`, agent or known_hosts.
- **Closed operation set.** No operation takes a command string, URL host, argv or host path. The SSH "probe" is a key into a constant table.
- **Cleanup is scoped and verified.** Removal uses labels only and never prunes. Images are kept on `lab down`.

## 6. Defects (found by the internal review pass and fixed)

| ID | Severity | Defect | Fix | Regression test |
|---|---|---|---|---|
| D3-DEF-001 | High (safety/integrity) | `linuxforge cleanup` (`DockerBackend.list_owned/cleanup` without a run id) selected every container labelled `io.linuxforge.owned=true`. It would have force-removed the running Compose lab's containers and left its networks and state directory orphaned | Generic cleanup now selects only per-run containers (the `io.linuxforge.run` label is required in both the filter and the pre-delete double-check). The Compose lab is removed only by `lab down` | `tests/docker/test_default_lab.py::test_generic_cleanup_never_touches_the_compose_lab` |
| D3-DEF-002 | Low | `ssh_run` used a fixed 20 s timeout that ignored the step deadline | Takes `timeout` and is called with `ctx.remaining()` (capped at 20 s) | Covered by the EXP-033 runs; unit tests of the argv rules |
| D3-DEF-003 | Low (docs) | Text in `compose.yaml` and the Day 3 plan said credentials are copied with `docker compose cp`, and listed openssh-client in the client image | Text corrected to the root-owned tar stream (`docker cp -`) and netcat-openbsd | — |
| D3-DEF-004 | Low (test hygiene) | Two history tests leaked sqlite connections (the gate run's 2 ResourceWarnings) | `contextlib.closing` | Suite passes with `-W error::ResourceWarning` |

**Other review notes (no change needed):**

- `up` refuses to start when *any* labelled lab container or network exists, so a stale lab directory is removed only when no lab is running and the directory carries the marker.
- The `ready` times in the state file are measured after `docker compose start` returns. `compose start` already waits for the DB health check (because `web` has `depends_on: service_healthy`), so they are not total start-up times.
- Lab subnets (`10.213.x`) are inside rootless Docker's namespace, are not host addresses, and are recorded unredacted on purpose.

## 7. Requirements status (generator; `--check` OK)

- **Requirements:** 178 VERIFIED, 19 IN_PROGRESS, 6 IMPLEMENTED, 10 DONE, 6 BLOCKED, 190 NOT_STARTED (409 total).
- **Syllabus trace:** 59 VERIFIED, 9 IN_PROGRESS, 122 NOT_STARTED (190 rows).
- **Newly VERIFIED:**
  - EXP-028/029/033/034/035;
  - NET-006/008/009/013;
  - SVC-01/02/03/09/10;
  - SEC-018;
  - SAFE-03, SAFE-14;
  - CLI-06/18;
  - CLI-13 (implemented on Day 2; its status was corrected);
  - PKG-11;
  - GATE-G3 DONE.
- **Partial (IN_PROGRESS):**
  - NET-001/002/007/010: lab-side only; the host or class C parts are pending;
  - SVC-04: DNS done, DHCP is class C;
  - SVC-11;
  - ADV-01;
  - SUB-S04, SUB-S05.

## 8. Release-target tracking (verified only)

| Metric | Now | MIN / TGT / STR |
|---|---|---|
| Experiments verified | 34 (Day 1–2: 29; Day 3: EXP-028, 029, 033, 034, 035) | 30 / 45 / 60 |
| Bash scripts verified | 25 | 15 / 25 / 25 |
| Fault scenarios verified | 0 | 5 / 8 / 10 |
| Tests passing | 655 | 70 / 120 / 150+ |
| Benchmarks | 0 | 3 / 5 / 8 |
| Backends in use | 2 (native, rootless Docker: run containers and the Compose lab); VM qualified for boot only | 2 / 2 / 3 |

## 9. Decision and handover

**G3 PASS. Day 3 is integrated into `main` locally by fast-forward.** The hash is recorded in `PROGRESS_TRACKER.md`.

**Day 4 (`MASTER_EXECUTION_PLAN.md`, G4):** fault injection and recovery, with five verified fault/recovery scenarios. The default lab provides service-level fault targets (for example, stopping a lab service and verifying recovery by health probes rather than by restart alone).

**Carried items:**

- EXP-021…026 need the owner's storage authorization;
- SEC-004 needs a guided su-to-root demonstration;
- CORE-004 needs re-evaluation;
- package install/remove needs a networked disposable container (U4-15);
- EXP-037…042 target services remain optional (descope ladder).
