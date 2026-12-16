# LinuxForge 1.0.0 threat model

Written for the reviewer. It states what the design *claims* so the review can test it. It is not evidence that the claims hold.

## 1. Assets

| Asset | Why it matters |
|---|---|
| The host's files, processes, accounts, network, packages and disks | LinuxForge runs on a student's own machine. Damage outside LinuxForge's own resources is the worst outcome |
| Other containers and images on the same Docker daemon | They belong to other projects |
| The trustworthiness of a run's status | A false PASS misleads the student and the examiner (academic integrity) |
| Evidence bundles | They are the record of what happened; they must detect modification |
| Lab secrets: per-lab CA key, server key, DB password, SSH keys | These are local only, but must not leak into evidence or git |
| Host identity in evidence: host name, user, home path, IPs, MACs | Bundles are meant to be shared (redaction requirement) |

## 2. Actors and trust

| Actor | Trust | Notes |
|---|---|---|
| The user running the CLI | Trusted to run it; **not trusted to be careful** | Must not be able to damage the host by mistake through a definition or argument |
| Experiment definition (YAML) author | **Untrusted input** | A definition is data. It may be hostile: unknown operations, hostile parameters, all-optional assertions (FIN-DEF-002), deep YAML, YAML tags |
| Evidence bundle contents (when verifying or rendering) | **Untrusted input** | Anyone may hand over a bundle. Rendering must be inert; verification must not crash or read outside the bundle |
| Lab containers and their output | Semi-trusted | Output is parsed as data, bounded and escaped |
| Another process of the same user | Out of reach | It can race the workspace. Narrowed, not prevented (documented limitation) |
| Root, the kernel, the Docker daemon | Trusted platform | Out of scope |
| The network | Not involved | Lab ports bind to 127.0.0.1. No outbound traffic except package installation |

## 3. Trust boundaries

```
 YAML definition ──(safe loader, strict schema, closed registry)──> typed operation calls
 typed operation ──(argv, allowlisted program, fixed PATH, minimal env, timeout, output cap)──> subprocess
 native operation ──(owned 0700 workspace, dir fds, O_NOFOLLOW/O_NONBLOCK, ledger)──> host filesystem
 container operation ──(docker --context rootless, endpoint and rootless mode verified, labels, cap_drop,
                        no-new-privileges, limits)──> rootless daemon
 lab ──(Compose project "linuxforge", 127.0.0.1 ports, internal backend network)──> LAMP, DNS, SSH
 bundle on disk ──(verify_bundle: SHA256SUMS + manifest, no symlinks or special files, strict JSON;
                   only verified bytes are used)──> report and overview renderers ──(autoescape, CSP)──> browser
```

## 4. Threats and claimed mitigations

| # | Threat (STRIDE) | Claimed mitigation | Where |
|---|---|---|---|
| T1 | Command injection through YAML or a parameter (E) | No shell; closed registry; Pydantic models reject option-like and non-ASCII values; argv lists | `core/executor.py`, `core/registry.py`, `operations/*` |
| T2 | Writing or deleting outside LinuxForge's resources: symlink, hard link, `..`, FIFO, device (T, D) | Owned workspace with marker and ledger; descriptor-relative opens; `O_NOFOLLOW`/`O_NONBLOCK`; only ledgered paths are removed; renames are atomic no-replace (`renameat2`, LF-REV-003); storage guard | `core/workspace.py`, `safety/*` |
| T3 | Signalling processes that are not ours (D) | Only process groups LinuxForge started; EPERM tolerated (HRD-001); no `pkill`/`killall` | `core/executor.py` |
| T4 | Root-equivalent Docker access or escape (E) | Rootless context only (endpoint plus `name=rootless` checked); no privileged mode, host namespaces, `docker.sock` or broad mounts; `cap_drop ALL` | `backends/docker.py`, `laboratories/compose.yaml` |
| T5 | Deleting other projects' containers, or the lab by accident (D) | Ownership label **and** per-run label required; the Compose lab only by `lab down`; never prune (D3-DEF-001) | `backends/docker.py`, `lab/environment.py` |
| T6 | Lab exposed to the network (I) | 127.0.0.1 port bindings; collision-checked plan; internal backend network | `lab/plan.py`, `compose.yaml` |
| T7 | SQL injection or XSS in the lab app (T, I) | Allow-list regex per input; prepared statements; JSON responses; 405 for other methods; `.inc` denied | `laboratories/docker/lab-web/app/*.php`, `httpd-lab.conf` |
| T8 | Weak TLS or wrong identity (S, I) | Per-lab CA; TLS 1.2/1.3 only; clients verify against the lab CA and name | `lab/pki.py`, `httpd-lab.conf`, `lab/clients.py` |
| T9 | Secrets in git or evidence (I) | Generated at `lab up` under the user's state directory; mode 0600; deleted from the inbound copy; evidence is redacted | `lab/pki.py`, entrypoints, `safety/guards.py` |
| T10 | A false PASS (R, academic integrity) | Status precedence `worst()`; failed cleanup forces FAIL; recovery PASS only after confirm, detect, restore and verify; at least one mandatory assertion required (FIN-DEF-002); a type mismatch fails every comparison (LF-REV-002) | `core/lifecycle.py`, `core/recovery.py`, `core/schema.py` |
| T11 | Undetected evidence tampering (T) | SHA256SUMS plus manifest file list and agreement with the record; strict JSON; no symlinks or special files. **Integrity only, not authorship**: a full rewrite with recomputed sums verifies | `evidence/verify.py` |
| T12 | Hostile evidence crashing or deceiving the verifier, renderer or terminal (D, S) | Depth limits; duplicate-key rejection; display truncation; Jinja2 autoescape; CSP; markup-free console | `evidence/*`, `cli.py` |
| T13 | Script execution from a rendered page (E in the browser) | Reports: CSP `default-src 'none'`, no script. Overview: exactly one inline script, allowed by its SHA-256 hash; links only to run-ID-named `report.html` files | `evidence/report.py`, `evidence/overview.py` |
| T14 | Host identity leaking through shared bundles (I) | Redactor for host name, user, home, IPv4/IPv6 and MAC in every evidence file | `safety/guards.py`, `evidence/writer.py` |
| T15 | Supply chain (T) | Exact-version lock (not hashes); SBOM; reproducible build; GitHub Actions pinned by tag | `requirements.lock`, `docs/release/` |
| T16 | A run stalling past its timeout, so cleanup never happens (D) | One monotonic deadline for every stream: stdout, stderr and, since LF-REV-001, the stdin data (written non-blocking, whatever the pipe size); the process group is terminated on expiry | `core/executor.py` |

## 5. Accepted limitations (not to be counted as findings unless the reviewer disagrees with the acceptance)

These are documented in `docs/limitations.md` and `SECURITY.md`:
- same-user TOCTOU races on the workspace are narrowed, not eliminated;
- bundles are not signed;
- dependencies are pinned by version, not by hash, and no vulnerability database was scanned;
- lab services are not hardened for network exposure;
- no independent review has yet taken place (A11 and A18).
