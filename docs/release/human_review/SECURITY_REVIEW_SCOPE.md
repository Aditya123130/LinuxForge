# A11 security review scope

**Criterion (docs/release/qualification/ACCEPTANCE_CRITERIA.md §4).** A11: "No known high-severity safety defects". The verification method there is an independent security review report.

**System.** LinuxForge 1.0.0 is a single-user CLI tool. It runs educational Linux experiments, fault injection and recovery checks:
- on the user's own host, read-only or inside an owned workspace;
- in rootless Docker containers;
- against a local Compose LAMP lab (loopback only).

It is not a network service, not a multi-tenant sandbox, and not a production tool (SAFE-10).

## In scope

| Area | Main source | Question for the reviewer |
|---|---|---|
| YAML execution restrictions | `core/yamlsafe.py`, `core/schema.py`, `core/catalogue.py`, `core/registry.py` | Can a definition cause anything other than registered operations with validated parameters? |
| Input validation | `operations/*.py` (Pydantic parameter models), `core/schema.py` | Can a parameter become a shell fragment, an option, a path escape or an unexpected type? |
| Command execution | `core/executor.py` | argv only, allowlisted programs, fixed `PATH`, minimal environment, timeouts, bounded output |
| Process ownership | `core/executor.py` (process groups), `operations/process.py` | Is only what LinuxForge started ever signalled? |
| Filesystem boundaries and cleanup | `core/workspace.py`, `operations/files.py`, `operations/workspace.py`, `safety/guards.py` | Symlinks, hard links, FIFOs, special files, permission restore, recursive delete only of ledgered paths |
| Destructive storage | `safety/storage.py` | Are physical or unspecified devices refused? |
| Docker isolation | `backends/docker.py`, `operations/container.py`, `laboratories/compose.yaml`, `lab/plan.py` | Rootless-only enforcement; no privileged mode, host namespaces, sockets or broad mounts; `cap_drop`; limits; labels; no prune |
| Network isolation | `laboratories/compose.yaml`, `lab/plan.py` | Ports bound to 127.0.0.1 only; internal backend network |
| LAMP input security | `laboratories/docker/lab-web/app/*.php` | Validation, prepared statements, method handling, error responses |
| TLS | `lab/pki.py`, `laboratories/docker/lab-web/` (httpd config) | Per-lab CA, protocol floor, certificate names |
| Secret handling | `lab/pki.py`, `lab/environment.py`, the lab entrypoints | Generated at `lab up`, mode 0600, never logged, never tracked |
| Evidence integrity | `evidence/writer.py`, `evidence/verify.py`, `evidence/index.py` | Tamper detection, path traversal, symlinks, strict JSON, TOCTOU (verified bytes only) |
| Report and overview rendering | `evidence/report.py`, `evidence/overview.py`, `evidence/theme.py` | XSS, CSP, the hash-pinned script, link targets, hostile numbers |
| Terminal output | `cli.py` (safe console) | Markup or escape-sequence injection from evidence |
| Recovery correctness | `core/recovery.py`, `operations/faults.py`, `core/lifecycle.py` | Can a failed recovery, failed verification or failed cleanup be reported as PASS? |
| Redaction | `safety/guards.py` (redactor), `evidence/writer.py` | Host name, user, home, IPv4/IPv6 and MAC in evidence |
| Package provenance | `pyproject.toml`, `requirements.lock`, `docs/release/sbom.cdx.json`, `docs/release/SHA256SUMS` | Reproducible build; pinned (not hashed) dependencies |

## Out of scope

- The disposable Rocky VM and the class-C guides (storage, SELinux, firewall). They are not automated in 1.0.
- The host OS, WSL2, Docker itself, PHP, MariaDB and httpd as products.
- Anything requiring root.
- Physical hardware.
- Availability under hostile local load: same-user races are a documented limitation (`SECURITY.md`).

## Claims made (for the reviewer to test, not to accept)

These are in `SECURITY.md`, `docs/safety-boundaries.md` and `THREAT_MODEL.md` §4.
