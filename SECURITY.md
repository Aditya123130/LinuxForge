# Security policy

LinuxForge is **educational software, not a hardened sandbox** (SAFE-10). It runs controlled Linux experiments, fault injection and recovery checks on resources it owns. The rules it enforces are in `docs/safety-boundaries.md`. This file says what it protects, how, and how to report a problem.

## Supported version

This policy covers the existing 1.0 application. It does not claim that a future development version has been qualified.

## What LinuxForge protects, and how

| Boundary | Mechanism | Tested by |
|---|---|---|
| No arbitrary commands | Experiments are YAML data bound to a closed registry of 100 Python operations. There is no shell, `eval` or string-built command. Subprocesses are argv lists of allowlisted programs, with a fixed `PATH`, timeouts and bounded output. Bounded stdin data is written non-blocking under the same deadline. | `tests/security/test_allowlist.py`, `tests/unit/test_executor.py`, `tests/regression/test_executor_stdin_deadline.py` |
| Hostile parameters | Every operation parameter is a strict Pydantic model (ASCII-only IDs, plain names, no option-like values where they could become options). | `tests/security/test_hostile_parameters.py` (200 cases over every string parameter) |
| Host files | Native operations write only inside an owned workspace: a 0700 directory with an ownership marker and an in-memory ledger. Files are opened `O_NOFOLLOW`/`O_NONBLOCK` through directory descriptors. Renames never replace an existing entry: `renameat2(RENAME_NOREPLACE)`, refused where unsupported. Nothing outside the ledger is deleted. | `tests/unit/test_workspace_guards.py`, `test_workspace_paths.py`, `tests/integration/test_workspace_tar.py`, `tests/regression/test_workspace_rename_noreplace.py` |
| Host processes | Only process groups that LinuxForge started are signalled, escalating from SIGTERM to SIGKILL. There is no `pkill` or `killall`. | `tests/unit/test_executor.py` |
| Privilege | The CLI refuses to run as root. sudo is never used. | `tests/cli/test_cli.py::test_root_refused` |
| Containers | Rootless Docker context only. Containers are labelled, with `cap_drop: ALL` plus named minimal capabilities, `no-new-privileges`, and memory and pids limits (the Compose lab also sets CPU limits). There is no `--privileged`, no host namespaces, no `docker.sock` or host mounts, and no prune. Lab ports bind to 127.0.0.1 only. | `tests/docker/*`, `tests/unit/test_docker_backend_paths.py` |
| Destructive storage | Physical and unspecified devices are refused by a guard. Storage labs run only inside the disposable VM, after owner authorization. | `tests/unit/test_workspace_guards.py::test_dangerous_targets`, `safety/storage.py` tests |
| Evidence integrity | Every bundle has SHA256SUMS and `manifest.json`. The verifier rejects tampering, symlinks, special files, duplicate JSON keys, deep nesting and contradictory metadata. This proves integrity, **not** authorship. | `tests/security/test_evidence_tamper.py`, `test_evidence_verify_paths.py` |
| Host identity in evidence | The host name, user name, home path, host IPv4 and IPv6 addresses and MAC addresses are redacted. | `tests/unit/test_guards_paths.py`, `tests/unit/test_workspace_guards.py` |
| Reports and terminal | HTML is rendered with Jinja2 autoescape and a CSP of `default-src 'none'`, and no scripts; only the overview page has one inline script, allowed by its SHA-256 hash. CLI output never interprets markup and escapes control characters. CSV text cells are neutralised for spreadsheets. | `tests/security/test_report_escaping.py`, `tests/cli/test_cli.py::test_hrd_025_*`, `tests/unit/test_benchmark.py::test_hrd_024_*` |

## Known limits

- A same-user process can race the workspace between checks. Directory descriptors, `O_NOFOLLOW` and `O_PATH` narrow that window; they do not eliminate it.
- SHA256SUMS detects modification, but anyone who can rewrite the whole bundle can recompute it.
- Lab services are deliberately simple. They are for local learning, not exposure to a network.
- The security testing was an internal self-review (`docs/history/development/SECURITY_ADVERSARIAL_TEST_REPORT.md`). A separate AI-assisted source review found five issues (LF-REV-001..005), all corrected (`docs/release/qualification/FINAL_REVIEW_FINDINGS_CLOSURE.md`). No independent human audit has been done.

The independent human reviews A11 and A18 are still pending; their material is the [human review package](docs/release/human_review/README.md). See also the [safety boundaries](docs/safety-boundaries.md) and the full list of [limitations](docs/limitations.md).

## Reporting a vulnerability

Do not open a public issue for a security problem. Use GitHub's private form instead: [Report a vulnerability](https://github.com/Aditya123130/LinuxForge/security/advisories/new). Only the repository owner and people they invite can read it.

Please include:
- the LinuxForge version or commit;
- the command you ran;
- what happened and what you expected.

This is a small project maintained by one person, so there is no guaranteed response time.

Never test against systems you do not own.
