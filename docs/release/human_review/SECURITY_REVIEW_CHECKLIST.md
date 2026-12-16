# A11 security review checklist (for the independent reviewer)

**Review details:**
- Reviewed commit: `____________________`
- Archive SHA-256: `____________________`
- Reviewer: `____________________`
- Date: `__________`

**How to fill it in:**
- Mark each item **OK**, **FINDING (ID)**, **NOT EXAMINED** or **N/A**.
- Notes are optional.
- Nothing below is pre-filled.

| # | Area | Question | Result | Notes |
|---|---|---|---|---|
| 1 | YAML | Can a definition execute anything other than a registered operation (tags, aliases, unknown ops, extra fields)? | | |
| 2 | YAML | Can a definition make a run PASS without a meaningful mandatory check? | | |
| 3 | Validation | Can any parameter reach argv as an option, a shell fragment or a path outside the workspace? | | |
| 4 | Execution | Is every subprocess started only through `core/executor.py`, with argv, an allowlist, a fixed PATH, a minimal environment, a timeout and an output cap? | | |
| 5 | Execution | Can an allowlisted program be used to run arbitrary code (interpreter, `-exec`, `--config`)? | | |
| 6 | Processes | Can LinuxForge signal a process it did not start? | | |
| 7 | Privilege | Is root refused on every entry point; is sudo absent? | | |
| 8 | Filesystem | Symlink, hard link, FIFO, device, `..` and rename-over: can any write or delete escape the workspace? | | |
| 9 | Filesystem | Is permission and ownership restored on cleanup? Are only ledgered paths removed? | | |
| 10 | Cleanup | Can `linuxforge cleanup` remove anything not created by LinuxForge (other containers, the Compose lab, foreign directories)? | | |
| 11 | Storage | Can any automated path touch a block device? | | |
| 12 | Docker | Can LinuxForge be made to use a rootful daemon (DOCKER_HOST, context override, endpoint spoofing)? | | |
| 13 | Docker | Privileged mode, host namespaces, `docker.sock`, host mounts, capabilities: any present? | | |
| 14 | Docker | Are resource limits actually enforced? | | |
| 15 | Network | Are all lab ports loopback-only? Are DB and DNS unreachable from the host? | | |
| 16 | LAMP | SQL injection, XSS, method confusion, information leakage in errors | | |
| 17 | TLS | Protocol floor, certificate validation by clients, key storage | | |
| 18 | Secrets | Any secret in git, evidence, logs, the review archive or the wheel/sdist? | | |
| 19 | Evidence | Can a modified bundle verify? Can verification read outside the bundle or crash? | | |
| 20 | Evidence | Is the integrity-not-authorship limit stated accurately everywhere? | | |
| 21 | Rendering | XSS or script execution in run reports, campaign reports or the overview page from a hostile bundle | | |
| 22 | Terminal | Can evidence content drive the terminal (markup, ESC, OSC)? | | |
| 23 | Recovery | Can a fault scenario report PASS when recovery, verification or cleanup failed? | | |
| 24 | Status | Can an internal error be reported as PASS or FAIL rather than ERROR? | | |
| 25 | Redaction | Do host name, user, home, IPs or MACs appear in a bundle or a tracked file? | | |
| 26 | Supply chain | Does the build reproduce? Are dependencies pinned? Is the SBOM accurate? | | |
| 27 | Documentation | Do `SECURITY.md`, `docs/limitations.md` and the threat model claim anything the code does not do? | | |

**Areas not examined, and why:** ______________________________________________

**Findings recorded in `REVIEW_FINDINGS.csv`:** IDs ______________________
