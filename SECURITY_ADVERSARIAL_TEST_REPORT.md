# LinuxForge 1.0: security and adversarial test report (Days 1-5 retrospective)

- Date: 2026-12-08 to 2026-12-09.
- Branch: `hardening/days1-5`. It was created from `a864e59`, the G5 pre-audit record.
- Reviewer: Claude Code, the sole engineering agent.

**Review status: internal self-review only.** No independent or external security review took place. Nothing in this document claims one.

## 1. Scope, rules of engagement and isolation

Every adversarial test targeted LinuxForge itself or resources that LinuxForge owns and labels:
- its own process groups;
- its own run workspaces under `$XDG_STATE_HOME/linuxforge/work/`;
- evidence bundles in temporary directories;
- the rootless Compose lab (project `linuxforge`; ports on 127.0.0.1 only);
- disposable per-run containers.

Nothing targeted any of the following:
- Windows;
- the host's accounts, network, firewall or disks;
- other Docker projects, other repositories or other WSL distributions;
- any public, campus or home network address.

The following were not used:
- port scanning outside the lab's own published loopback ports;
- network flooding;
- fork bombs (process limits were tested only inside a capped container cgroup, EXP-054);
- container-escape exploitation.

Isolation boundaries used by the test records below:

| Code | Boundary |
|---|---|
| P | A process group owned by the test, bounded by `BoundedExecutor` timeouts and output caps |
| W | An owned workspace (0700 directory with an ownership marker) or a pytest `tmp_path` |
| E | An evidence bundle in `tmp_path`, read only through the verifier |
| L | The rootless Compose lab: internal backend network, `cap_drop: ALL`, `no-new-privileges`, ports on 127.0.0.1 |
| C | A disposable per-run container (`--network none`, capability profile, memory and pids limits) |
| S | Static inspection of tracked files and dependency metadata; nothing executed against a service |

## 2. Campaign summary

| Campaign | Target | Tests (executed) | Findings | Result |
|---|---|---|---|---|
| A | Executor: subprocess, timeouts, process groups | 9 new cases in `tests/unit/test_executor.py` (25 in the file) | HRD-001, HRD-002 | fixed; regression tests pass |
| B | Owned workspace: FIFOs, permissions, links, stale cleanup | 8 + 18 new cases (`test_workspace_guards.py`, `test_workspace_paths.py`) | HRD-003..007 | fixed; regression tests pass |
| C | Evidence integrity, JSON parsing, index, redaction | 6 + 34 new cases (`test_evidence_tamper.py`, `test_evidence_verify_paths.py`) plus 2 in `test_workspace_guards.py` | HRD-008..013 | fixed; regression tests pass |
| D | Operation parameters (registry-wide hostile corpus) | 200 collected cases (`tests/security/test_hostile_parameters.py`) | HRD-014..016 | fixed; regression tests pass |
| E | Bash lab scripts: awkward names, archive traversal | 5 new cases (139 in `test_bash_lab_scripts.py`) | HRD-017..020 | fixed; regression tests pass |
| F | Lab services (LAMP, TLS, SSH) and container runtime configuration | live helper `_lamp_adversarial` (runs once per lab cycle in `tests/docker/test_default_lab.py`), EXP-033 unauthorized-key steps, `docker inspect` review | HRD-021..023; SEC-017 gap closed | fixed; verified live 2026-12-08 |
| G | Recovery engine, CSV exports, terminal output | 9 recovery + 1 CSV + 2 terminal cases | HRD-024, HRD-025 (the recovery engine had no defect) | fixed; regression tests pass |
| H | Supply chain: pins, licences, CI permissions, secrets, image pins | static review (S) plus one image rebuild | H-01..H-05 (see §5) | H-05 closed; H-01/H-02 open for owner disposition; H-03 not performed; no secrets found |

Severity counts of security findings:

| Severity | Count | Findings |
|---|---|---|
| Critical | 0 | — |
| High | 0 | — |
| Medium | 8 | HRD-001, 003, 004, 005, 008, 009, 010, 025 |
| Low-Medium | 2 | HRD-016, HRD-020 |
| Low | 15 | HRD-002, 006, 007, 011..015, 017..019, 021..024 |
| Informational | 5 | H-01..H-05 |

All 25 security findings (HRD-001..025) are closed, each with a regression test.

## 3. Findings

Each finding follows the same format:
- **Repro:** how it was reproduced.
- **Exp/Act:** expected versus actual behaviour.
- **Fix:** the correction.
- **Test:** the regression test.

All "Test" entries passed in the full-suite run recorded in `COVERAGE_IMPROVEMENT_REPORT.md`.

### Campaign A: executor (fix commit `5e755f6`)

**HRD-001 (Medium).**
- Component: `core/executor.py` `_ProcessLedger.terminate_all` / `_signal_group` (`src/linuxforge/core/executor.py:85`, `:88`). Requirements: CORE-012, SAFE-07.
- Repro: a recorded process group vanishes and its id is reused by another user's process. `killpg` then raises EPERM. The test monkeypatches `os.killpg` to raise `PermissionError`.
- Exp/Act: expected, cleanup treats the group as not ours and continues. Actual, EPERM was treated as "alive", and the SIGKILL step raised `PermissionError` out of cleanup.
- Root cause: `_group_alive` and `_signal_group` treated only `ProcessLookupError` as gone.
- Fix: `PermissionError` is suppressed when signalling, and the group is reported not alive.
- Test: `tests/unit/test_executor.py::test_eperm_on_a_reused_group_id_never_crashes_cleanup`.

**HRD-002 (Low).**
- Component: `core/executor.py` (`:95` `_wait_gone`, `:99` `_reap_leader`). Requirement: CORE-012.
- Repro: a group leader that ignores SIGTERM is killed, but stays a zombie until reaped.
- Exp/Act: expected, the group is reported gone after SIGKILL. Actual, the zombie leader kept `killpg(pgid, 0)` succeeding, so the group looked alive for the whole grace period.
- Fix: `_wait_gone` reaps the leader with `waitpid(WNOHANG)` after SIGTERM and after SIGKILL.
- Tests: `test_terminate_all_escalates_to_sigkill_for_a_group_ignoring_sigterm` and `test_stop_owned_escalates_and_reaps`.

### Campaign B: owned workspace (fix commit `5e755f6`)

**HRD-003 (Medium).**
- Component: `Workspace.append` (`src/linuxforge/core/workspace.py:246`). Requirements: SAFE-01, SAFE-02.
- Repro: another same-user process swaps an owned file for a FIFO, then the run calls `append`.
- Exp/Act: expected, a refusal. Actual, `open(O_WRONLY)` blocked forever because no reader was present.
- Fix: `O_NONBLOCK`. The open fails with ENXIO, or the regular-file check refuses the entry.
- Test: `tests/unit/test_workspace_guards.py::test_h_def_append_refuses_a_swapped_in_fifo_without_blocking`. It runs under a 3 s `SIGALRM` guard.

**HRD-004 (Medium).**
- Component: the stale-workspace marker read (`_read_marker`, `workspace.py:456`). Requirements: SAFE-07, CLI-17.
- Repro: the ownership marker of a stale run directory is replaced by a FIFO, or by a 10 MB file.
- Exp/Act: expected, the directory is skipped as not proven owned. Actual, `cleanup` hung on the FIFO; a huge marker was read whole.
- Fix: the marker is opened `O_NOFOLLOW|O_NONBLOCK`, must be a regular file, and only 257 bytes are read.
- Test: `test_h_def_stale_cleanup_never_blocks_on_or_trusts_a_fifo_or_huge_marker`.

**HRD-005 (Medium).**
- Component: `_purge_dir` (`workspace.py:493`). Requirements: SAFE-07, CLI-17.
- Repro: an experiment leaves a 0000 directory in a stale run directory.
- Exp/Act: expected, it is removed. Actual, `cleanup` crashed with `PermissionError`.
- Fix: the directory is pinned with `O_PATH|O_NOFOLLOW`, set to 0700 through `/proc/self/fd`, then listed.
- Test: `test_h_def_stale_cleanup_handles_a_mode_0000_directory`.

**HRD-006 (Low).**
- Component: `Workspace.teardown` (`workspace.py:419`). Requirement: CORE-012.
- Repro: an owned directory is left 0500 or 0000.
- Exp/Act: expected, a clean teardown. Actual, its children could not be removed.
- Fix: owned directories are restored to 0700 (best effort) before removal.
- Test: `test_h_def_teardown_restores_an_owned_directory_left_read_only`.

**HRD-007 (Low).**
- Component: `Workspace.teardown`. Requirement: SAFE-08.
- Repro: a teardown leaves some of the run's own entries behind.
- Exp/Act: expected, only true foreign entries are labelled foreign. Actual, the run's own leftovers were also listed as "not created by LinuxForge".
- Fix: teardown returns early while ledger entries remain.
- Test: `test_h_def_teardown_leftovers_never_call_own_entries_foreign`.

### Campaign C: evidence (fix commit `005d895`)

**HRD-008 (Medium).**
- Component: the verifier JSON parse (`src/linuxforge/evidence/verify.py:67` `strict_json`). Requirement: EVD-013.
- Repro: `result.json` is replaced by 200 000 nested arrays, and both SHA256SUMS and the manifest are recomputed.
- Exp/Act: expected, the bundle is invalid. Actual, `RecursionError` crashed `verify-evidence`.
- Fix: `strict_json` turns `RecursionError` into "JSON nested too deeply".
- Test: `tests/security/test_evidence_tamper.py::test_hrd_008_*`.

**HRD-009 (Medium).**
- Component: `verify.py:58` `_reject_duplicates`. Requirements: EVD-012, EVD-013.
- Repro: `{"status": "FAIL", "status": "PASS"}`.
- Exp/Act: expected, rejected. Actual, accepted. Python keeps the last key; other readers may keep the first.
- Fix: duplicate keys are a problem in the manifest, campaign and result records.
- Test: `test_hrd_009_duplicate_json_keys_are_rejected`.

**HRD-010 (Medium).**
- Component: `verify.py:270` `_agree`. Requirement: EVD-013.
- Repro: the manifest says `status: FAIL` (or a different experiment) while `result.json` says PASS, with checksums recomputed.
- Exp/Act: expected, invalid. Actual, valid.
- Fix: the manifest status and experiment must equal `result.json`; `bench_id` must equal `campaign.json`.
- Test: `test_hrd_010_*`. This fix caused HRD-026 (§4).

**HRD-011 (Low).**
- Component: `evidence/index.py:48`. Requirements: EVD-013, CLI-15.
- Repro: `manifest.json` is swapped after verification and before indexing (TOCTOU).
- Exp/Act: expected, the index uses the verified bytes. Actual, the file was re-read.
- Fix: the index parses `rep.contents["manifest.json"]`.
- Test: `test_hrd_011_history_index_uses_the_verified_bytes`.

**HRD-012 (Low).**
- Component: `safety/guards.py:75` `_host_ipv6_addresses`. Requirements: SAFE-09, EVD-006.
- Repro: output containing the host's global IPv6 address, in compressed or exploded form.
- Exp/Act: expected `<host-ipv6>`. Actual, the address was not redacted.
- Fix: addresses come from `/proc/net/if_inet6`, in both spellings, longest first.
- Test: `tests/unit/test_workspace_guards.py::test_hrd_012_*`.

**HRD-013 (Low).**
- Component: `evidence/writer.py:49` `RESERVED_MANIFEST_KEYS`. Requirement: EVD-012.
- Repro: a caller passes `run_id` or `files` in `manifest_extra`.
- Exp/Act: expected, a refusal. Actual, the writer's own values were overridden.
- Fix: a clash raises `EvidenceError`.
- Test: `test_hrd_013_writer_refuses_caller_supplied_reserved_manifest_keys`.

### Campaign D: operation parameters (fix commit `3ca401c`)

**HRD-014 (Low).**
- Component: the ID patterns (`core/schema.py:20`, `core/suites.py`, `lab_services.py`, `writer.py:27`, `backends/docker.py:46`). Requirement: CORE-002.
- Repro: `EXP-٠٠١` (Arabic-Indic digits).
- Exp/Act: expected, rejected. Actual, accepted, because `\d` in Pydantic's Rust regex and in Python `re` is Unicode-aware.
- Fix: `[0-9]` replaces `\d`.
- Test: `tests/security/test_hostile_parameters.py::test_hrd_014_identifier_patterns_are_ascii_only`.

**HRD-015 (Low).**
- Component: the `DnsName` parameter (`operations/lab_services.py:43`). Requirements: SAFE-02, SVC-04.
- Repro: `+short` or `-x` as a DNS name.
- Exp/Act: expected, rejected. Actual, the value reached `dig` as an option.
- Fix: names must start `[a-z0-9]`, with each label 1-40 characters.
- Test: the registry-wide corpus in `test_hostile_parameters.py`.

**HRD-016 (Low-Medium).**
- Component: `operations/bash_lab.py:102` `check_native_args`. Requirements: SAFE-01, SAFE-02.
- Repro: native `bash_lab_run` with arguments `/etc/passwd`, `../x` or `~`.
- Exp/Act: expected, only workspace-relative arguments. Actual, they were passed through to the script.
- Fix: absolute, `..` and `~` arguments are refused, except a declared read-only allowlist (`disk_monitor.sh /`).
- Test: `test_hrd_016_*` (2 cases).

The corpus test feeds every string-typed parameter of every registered operation (99 at the time; 100 after NET-007's `inspect_hostname`) 23 hostile values (shell metacharacters, traversal, absolute and device paths, NUL, newline suffixes, Unicode digits, a bidi override, `%n`, a 5000-character value) and 3 option-like values. Free-text parameters are listed explicitly with a justification. `lab_registry_list.category` stays deliberately hostile: it is the EXP-035 SQL-injection probe.

### Campaign E: Bash lab scripts (fix commit `9a8da39`)

All four run with the scripts in a `tmp_path` working directory (W).

**HRD-017 (Low).** `scripts/bash_lab/awk_count.sh:14` (SCR-09). A file named `x=1` was read by awk as a variable assignment. Fix: relative names are passed as `./name`. Test: `tests/integration/test_bash_lab_scripts.py::test_hrd_017_*`.

**HRD-018 (Low).** `delete_lines.sh:18` and `cleanup.sh` (SCR-05, SCR-25). A name starting with `-` reached `mktemp` and `find` as an option. Fix: `./`-prefixed operands. Test: `test_hrd_018_*`.

**HRD-019 (Low).** `backup.sh:19` (SCR-20). A failed digest produced an empty `.sha256` with exit 0. Fix: the digest must match `^[0-9a-f]{64}$`; `cut --` is used. Test: `test_hrd_019_*`.

**HRD-020 (Low-Medium).** `restore.sh` (SCR-21).
- Repro: an archive member named `a b/../../x`. The space split the verbose listing, so the `..` check saw a truncated name.
- Exp/Act: expected, refused before extraction. Actual, the check was bypassed. GNU tar's own protections still applied; LinuxForge's validation did not.
- Fix: names come from `tar --list` (one per line) and are checked against `/*|*..*|*\\*`.
- Test: `test_hrd_020_restore_refuses_a_dotdot_member_hidden_behind_a_space`.

### Campaign F: lab services (fix commit `8b34073`; lab image rebuilt)

**HRD-021 (Low).** `laboratories/docker/lab-web/httpd-lab.conf:32` (SVC-01, SVC-09). The response leaked `X-Powered-By: PHP/8.5.x`. Fix: `Header always unset X-Powered-By`. Test: `tests/docker/test_default_lab.py::_lamp_adversarial`.

**HRD-022 (Low).** `app/registry.php:57` (SVC-09). A duplicate run id or an unknown experiment answered 503, which hid the client error. Fix: MariaDB 1062 → 409, 1452 → 400, otherwise 503. Test: same helper.

**HRD-023 (Low).** `httpd-lab.conf:35` (SVC-09, SAFE-05). The request body was unbounded. Fix: `LimitRequestBody 65536`; a 100 KB POST now gets 413. Test: same helper.

Live verification on 2026-12-08 with lab `20261208T131629Z-a4114ba9`:
- SQL injection, XSS and array parameters → 400, with no reflection and no PHP warning;
- `db.inc` → 403;
- PUT, DELETE and OPTIONS → 405;
- duplicate run id → 409; unknown experiment → 400; oversized body → 413; no `X-Powered-By`;
- TLS 1.2 or 1.3 only;
- the handshake fails with the system trust store, with a wrong host name, and with TLS ≤1.1.

SEC-017 (gap, not a defect): EXP-033 now also proves that an unauthorized ephemeral ed25519 key is refused, with no command output. The 12/12 assertions passed live.

Container runtime review (`docker inspect` of the running lab): no privileged containers, no host PID/network/IPC namespace, no bind mounts of host paths, `cap_drop: ALL` with minimal additions, `no-new-privileges`, and memory/pids limits set. Informational: the lab services do not use a read-only root file system, because their entrypoints install secrets at first start. This is now documented accurately in the case studies (HRD-027).

### Campaign G: recovery, exports and terminal output

Recovery engine (commit `d580fc5`): **no defect found.**
- Cases covered: an injection error gives ERROR; a lying probe, where `"yes"` stands in for a bool, is never healthy; a restart that changes data is FAIL, not recovered; a deadline during detection or recovery gives TIMEOUT; a recovery action overrunning its own timeout is recorded as `timeout`; a verify-step error gives ERROR; repeated runs are independent.
- Every non-PASS case still restores the target in cleanup.
- `core/recovery.py` reached 100% line and branch coverage.

**HRD-024 (Low).**
- Component: `benchmarking/campaign.py:415` `csv_text_cell`. Requirements: EVD-011, BM-04.
- Repro: a trial reason beginning with `=HYPERLINK(...)`, `+`, `-`, `@`, TAB or CR is written to `trials.csv`.
- Exp/Act: expected, inert in spreadsheets. Actual, it is evaluated as a formula.
- Fix: these cells are prefixed with `'` (OWASP). The unmodified text is kept in `campaign.json` under `trial_records`.
- Test: `tests/unit/test_benchmark.py::test_hrd_024_*`.

**HRD-025 (Medium).**
- Component: the CLI output layer (`src/linuxforge/cli.py:40` `_UNSAFE_CHARS`, plus `SafeConsole` and `SafeTable`). Requirements: CLI-16, EVD-013, SAFE-09.
- Repro: (1) A SHA256SUMS entry `0…0  [/x]` was printed through Rich markup and crashed `verify-evidence` with a MarkupError traceback. (2) A bundle file named `e\x1b[2Jz` sent a clear-screen ESC sequence raw to the terminal.
- Exp/Act: expected, an INVALID report with inert text. Actual, a crash, or terminal control by bundle contents.
- Root cause: the Rich consoles parsed markup in strings derived from evidence, logs and errors, and printed C0/C1 controls verbatim.
- Fix: the consoles never parse markup or emoji. Every printed string has C0/C1 controls and bidirectional overrides escaped. Styling comes only from fixed styles.
- Tests: `tests/cli/test_cli.py::test_hrd_025_*`, plus the container-log case in `tests/cli/test_cli_paths.py::test_lab_up_failures`.

## 4. Non-security defects found by the same campaign

**HRD-026 (Low).** A regression caused by the HRD-010 fix: EXP-060's hand-built bundle lacked `experiment` in `result.json`. The full suite caught it (`test_day2_experiments.py[EXP-060]`). Fixed in `a082f54`.

**HRD-027 (Low).** The case studies cited wrong experiment IDs and overstated container isolation and limit enforcement. Fixed in `778404e`.

**HRD-028 (Low).** `ws_tar_extract` combined `--keep-old-files` with `--no-overwrite-dir`, which GNU tar 1.35 rejects, so every extraction failed. Found by the coverage review; no experiment used the operation. Fixed in `d58bc01`. The new archive tests (`tests/integration/test_workspace_tar.py`) also show that traversal, absolute, symlink, hard-link, FIFO and over-deep members are refused before anything is extracted.

All three are in `DEFECT_CLOSURE_MATRIX.csv`.

## 5. Campaign H: supply chain (static review, 2026-12-09)

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| H-01 | Informational | `.github/workflows/ci.yml` pins actions by tag (`actions/checkout@v4`, `actions/setup-python@v5`), not by commit SHA. The workflow has `permissions: contents: read` and `persist-credentials: false`. It has never run on hosted runners (push not approved). | OPEN for the owner. Resolving SHAs needs GitHub access; do it when publication is authorized. |
| H-02 | Informational | `requirements.lock` pins exact versions (32 packages; `pip freeze` matches the venv exactly) but has no `--hash` entries. | OPEN, accepted for 1.0. Hashes need the distribution files, and no network download was made. |
| H-03 | Informational | No vulnerability database scan (pip-audit or OSV) was run. It would send the dependency list to an external service and install a new tool. | NOT PERFORMED; the owner may run `pip-audit -r requirements.lock`. |
| H-04 | Informational | Licences: all runtime dependencies are permissive (MIT, BSD-2/3, ISC, PSF-2.0, Apache-2.0) and compatible with Apache-2.0. Two dev-only tools have other licences: shellcheck-py bundles the GPL-3.0 shellcheck binary, and pathspec is MPL-2.0. Neither is distributed in the wheel. | No action. |
| H-05 | Informational | Images: every lab Dockerfile pins the Alpine base by digest, and the service packages were pinned to exact versions, except in `lab-base` (`acl shadow bash coreutils` unpinned). | CLOSED 2026-12-09: the installed versions were read from the existing image, then pinned (acl 2.3.2-r1, shadow 4.20.4-r1, bash 5.3.9-r2, coreutils 9.11-r3). The image was rebuilt to prove the pins resolve, and the superseded owned image was removed by ID. |

Secret scan, over the 295 tracked files and the git history authors:
- no private keys;
- no GitHub, AWS, Slack, OpenAI or Google token patterns;
- no hard-coded passwords (lab passwords are generated at `lab up` and never tracked);
- the host name and user name do not appear;
- no non-documentation private IP addresses (the only ones are the QEMU user-network `10.0.2.x` in the VM record and the documented default lab subnet);
- all commits use the repo-local noreply identity.

## 6. Limitations

- These tests show that specific attacks fail. They do not prove that no other attack exists.
- LinuxForge is an educational tool, not a hardened sandbox (SAFE-10).
- The tests cannot rule out a same-user process racing the workspace between checks. The design narrows the window with directory descriptors, `O_NOFOLLOW` and `O_PATH`, but does not claim to eliminate it.
- SHA256SUMS and `manifest.json` detect modification, not authorship. An attacker who rewrites every file and recomputes both still produces a "valid" bundle (EVD integrity statement).
- No independent review took place. MDP acceptance item A18 originally specified an external (Codex) review. That condition is recorded as outstanding for owner disposition in `POST_AUDIT_GATES.md`.
