# LinuxForge 1.0 — Day 3 Execution Plan (G3)

Branch `day3/lab`, created from `main` at `a99762b` (G2 integrated). Scope comes from `MASTER_EXECUTION_PLAN.md` (the Day 3 row) and ADR-06/07.

Claude Code is the sole engineering agent (A10). Reviews are internal self-review passes.

## G3 (from `ACCEPTANCE_CRITERIA.md`)

- `lab up` deploys the default lab twice from clean state.
- EXP-033 (SSH) passes.
- EXP-034 (Apache HTTP) passes.
- EXP-035 (HTTPS body, verified certificate and DB query) passes.
- Lab ports are bound to 127.0.0.1 only, and a test proves it.

## Design (within ADR-02/06/07; no architectural change)

| Topic | Decision |
|---|---|
| Orchestration | The Compose project `linuxforge` is defined in `laboratories/compose.yaml`, a static, reviewed file driven through the `docker compose` CLI in the **rootless** context only. A test parses the file and rejects privileged mode, host namespaces, devices, bind or volume mounts, docker.sock, unlabelled resources, missing limits and any published port not bound to 127.0.0.1. |
| Images | All built locally from the pinned Alpine digest with exact apk versions: `lab-web` (apache2 2.4.71, php85 8.5.13, mod_ssl), `lab-db` (mariadb 11.8.10), `lab-dns` (dnsmasq 2.93), `lab-ssh` (openssh-server 10.6_p2) and `lab-client` (bind-tools, curl, netcat-openbsd). Nothing is pulled at run time (`--pull never`). |
| Networks | `frontend` is the bridge network carrying the published ports. `backend` is `internal: true`, with no egress (db and dns only). Subnets are chosen at `lab up` from a candidate list starting at `10.213.7.0/24`, after checking host routes (`/proc/net/route`) and every existing Docker network for overlap (ADR-07). |
| Ports | Published as `127.0.0.1:<free port>` only (HTTP, HTTPS, SSH). Ports are chosen by test-binding on 127.0.0.1. The DB and DNS are never published. |
| Secrets and PKI | Created at `lab up` in `$XDG_STATE_HOME/linuxforge/lab/` (mode 0700): a lab CA, a server certificate whose SAN covers the lab names and 127.0.0.1, SSH host and client keys, `known_hosts`, and a DB app password. Host `openssl` and `ssh-keygen` run with argv fixed in code. Files are copied into the created containers as a root-owned tar stream (`docker cp -`; uid/gid 0, mode 0600), never bind-mounted. Keys are never written to evidence. |
| TLS verification | Python `ssl` with the lab CA as the only trust anchor and hostname checking on. Verification is never disabled (SAFE-14, SVC-10). |
| SSH | Host `ssh -F /dev/null` with BatchMode, IdentitiesOnly, the lab key and a strict `known_hosts`. The command is a closed enum. No agent, and no user `~/.ssh/config`. |
| State | `lab status` reads the state file and the labelled containers. `lab down` removes the project's containers and networks (images are kept), then the state directory, and verifies removal by label. |
| Experiments | Backend `docker` with new capability `lab_running`; read-only probe operations (`lab_https_get`, `lab_http_get`, `lab_ssh_run`, `lab_dns_lookup`, `lab_tcp_check`). Registry writes use a `lab`-class operation with a cleanup step. |

## Work packages (minimal path first)

| # | Task | Done when |
|---|---|---|
| 1 | Service images and `compose.yaml` | Images build. The safety test of the compose file passes. |
| 2 | `lab/` package covering subnet/port planning, PKI, up/down/status, and the CLI `lab up/down/status` | Up, then down, twice from clean state, with nothing left (test + record). |
| 3 | Probe operations and the `lab_running` capability | Unit tests for the TLS-verify and ssh argv rules. |
| 4 | EXP-033, 034, 035 (G3); EXP-028 and 029 (MIN) | PASS with verified evidence. |
| 5 | Port-binding test | Every published port of every owned container has HostIp 127.0.0.1. |
| 6 | Review pass, G3 script and record, report, matrices, integration | G3 PASS. |

Target services (Samba/FTP/TFTP/Squid/SMTP/TELNET, EXP-037…042) are added only if time allows; otherwise the descope ladder in `MASTER_EXECUTION_PLAN.md` §4 applies. Class C networking (EXP-027/030/031/032/036) stays VM or guided.

## Safety rules for Day 3

- Rootless context only.
- No host network, firewall or routing changes; the lab networks are Docker-managed bridges inside rootless Docker's own network namespace.
- No host port reachable beyond 127.0.0.1.
- No credentials in tracked files or evidence.
- Every resource is labelled `io.linuxforge.owned=true`, and removal is verified by label.
- No prune.
