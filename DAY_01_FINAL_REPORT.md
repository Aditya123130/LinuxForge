# LinuxForge 1.0 — Day 1 Final Report (gate G1)

Date: 2026-12-08 · Author: Claude Code (implementation) · Review: Codex (pending) · Decision: owner (pending)
Branch: `day1/core` (local only; nothing pushed, tagged or published, per A9)

## 1. Executive summary
Day 1 delivered an installable `linuxforge` package (1.0.0.dev1) with the full Day 1 CLI. It is built on:
- a strict, bounded YAML schema;
- an allowlisted operation registry (no shell, file-read, kill or Docker passthrough);
- read-only capability discovery;
- a bounded argv-only executor;
- an owned workspace;
- a seven-phase lifecycle;
- an assertion engine;
- atomic evidence bundles with a read-only verifier.

Three experiments run for real and PASS with verified evidence from a clean wheel install: EXP-001
(distribution), EXP-002 (kernel/architecture) and EXP-009 (file permissions in the owned workspace).

The other two environments are also qualified:
- **Rootless Docker backend foundation**: enforcement was observed for memory, pids, CPU, network-none and the read-only rootfs.
- **Rocky Linux 9.9 lab VM**: boots under KVM with SELinux enforcing, firewalld active, three blank data disks and the storage tooling present, and shuts down cleanly.

299 tests pass locally, with 87% coverage measured by coverage.py over statements and branches. All local quality gates pass. Hosted CI has **not run**.

**Engineering G1 evaluation: PASS.** All eight G1 checks hold (section 11), with one recorded exception: `report.html` is Day 5 scope, and its absence is recorded with a reason in every manifest.

## 2. Baseline identity
| Item | Value |
|---|---|
| Phase 0 baseline commit | `6826351ca32ddb7193265ed51f8a308b17d02b3c` on `main` (tree `9fcceb45…`, 35 files) |
| Day 1 commits (`day1/core`) | `e779343` build · `264dbb7` core · `f3310d8` evidence · `bd6f98f` backends · `d32eacc` EXP-001/002 + CLI · `c0a6834` tests · `e6316ed` CI + demo script · `32bc62f` provenance + previously-verified · `e343029` Rocky VM · `22c0e15` EXP-009 · plus the Day 1 documentation commit that adds this report |
| Commit identity | repository-local identity (global Git identity untouched) |
| Host | Ubuntu 26.04.1 LTS on WSL2, kernel 6.18 (x86_64), CPython 3.14.4 in `.venv/` |
| Governing PDFs | unchanged; checksums in `docs/phase0/pdf_checksums.sha256` |

## 3. Inventory
| Area | Files |
|---|---|
| Package (29 modules, 3,724 lines) | `src/linuxforge/`: `cli.py`; `core/` (yamlsafe, schema, registry, executor, workspace, context, capabilities, assertions, catalogue, lifecycle, status, errors); `evidence/` (writer, verify, provenance, index); `backends/` (native, docker); `operations/` (system, workspace); `safety/guards.py` |
| Experiment catalogue | `experiments/system/EXP-001.yaml`, `EXP-002.yaml`, `experiments/filesystem/EXP-009.yaml` (packaged as `linuxforge/_catalog`) |
| Tests (19 files, 2,185 lines) | `tests/{unit,integration,security,regression,cli,docker}` |
| Tooling | `pyproject.toml` (hatchling, Python ≥3.12), `requirements.lock`, `Makefile` (`make check`), `.github/workflows/ci.yml` (NOT RUN) |
| Scripts | `scripts/day1_demo.sh` (clean-install demo), `scripts/vm_rocky_qualify.sh` (VM prepare/boot/check/provision/shutdown/destroy) |
| Records | `docs/day1/` (see `docs/day1/EVIDENCE_INDEX.md`, checksums `docs/day1/SHA256SUMS`) |
| Plans/governance updated | `PROGRESS_TRACKER.md`, `CLAUDE.md`, `ENVIRONMENT_READINESS.md` §11, `RISK_REGISTER.md`, matrices (via generator), `DAY_02_EXECUTION_PLAN.md` |

CLI: `--help`, `--version`, `doctor [--json] [--no-docker] [--evidence-dir]`, `list [--json]`,
`inspect EXP-ID [--json]`, `run EXP-ID [--dry-run] [--evidence-dir] [--json]`, `verify-evidence PATH [--json]`,
`cleanup [--dry-run] [--docker/--no-docker] [--json]`. Exit codes per ADR-10: 0 OK/SKIP, 1 FAIL, 2 usage or definition
error, 3 ERROR, 4 TIMEOUT, 5 BLOCKED, 130 interrupted.

## 4. Requirements status (from the generator; `python3 docs/phase0/build_matrices.py --check` OK)
| Scope | VERIFIED | IMPLEMENTED | IN_PROGRESS | DONE | NOT_STARTED | Total |
|---|---|---|---|---|---|---|
| All requirements | 64 | 9 | 6 | 8 | 322 | 409 |
| Planned for Day 1 | 51 | 7 | 4 | 2 | 3 | 67 |

Day-1-planned items not VERIFIED, and why:
- **IN_PROGRESS**
  - SUB-S01 and SUB-S12: these are parents with later-day children.
  - PKG-11: `compose.yaml` is Day 3 work.
  - SAFE-09: HTML escaping is Day 5 work.
- **IMPLEMENTED, awaiting review or later scope**: PKG-01, SAFE-03, SAFE-04, SAFE-10, SAFE-12, SAFE-13, SAFE-15.
- **NOT_STARTED**: SAFE-06 (legacy protocols, Day 3), SAFE-14 (TLS trust, Day 3) and SAFE-16 (SELinux claims, Day 4). These are cross-cutting rules with nothing to apply yet.

Delivered ahead of plan and VERIFIED:
- SYS-001, SYS-002, FS-007;
- EXP-009;
- PKG-02, PKG-06;
- NEG-04…NEG-08, NEG-10, NEG-11.

Syllabus traceability (190 rows):
- VERIFIED: U4-14 (kernel information).
- IN_PROGRESS: U2-09, U4-11, LAB02-07.
- NOT_STARTED: the remaining 186.

## 5. Experiment verification
All three were run from a fresh venv containing only the built wheel, outside the repository
(`docs/day1/clean_install_demo_2026-12-08_r3.txt`). Each bundle was then re-verified with `verify-evidence`.

| Experiment | Backend / class | Operations | Assertions | Result | Bundle (local, git-ignored) |
|---|---|---|---|---|---|
| EXP-001 Linux distribution detection | native / A, read-only | `read_os_release`: os-release(5) parsed as data (quotes, escapes, `/usr/lib` fallback, malformed lines counted, `ID` default) | 7 (2 advisory) | **PASS** | `20261208T122618Z-65158834` |
| EXP-002 Kernel and architecture inspection | native / A, read-only | `read_kernel_identity` (uname(2) + `/proc/sys/kernel`), `run_uname` (fixed argv `uname -s -r -m`); sources cross-checked, no architecture assumed | 10 | **PASS** | `20261208T122618Z-5545ce39` |
| EXP-009 File permissions | native / A, owned workspace | create 0644 → stat → access → chmod 0400 → access → 0000 → access → 0600 → access; cleanup `ws_remove` | 15 | **PASS**; workspace removed and verified | `20261208T122619Z-9376010e` |

Each bundle contains:
- `manifest.json`, `environment.json` (redacted), `experiment.yaml` and `result.json`, the latter with provenance: definition SHA-256 and git commit (or null plus a reason for wheel installs);
- `stdout.log`, `stderr.log`, `assertions.json`, `metrics.csv`, `recovery.json` (not applicable, with a reason) and `cleanup.json`;
- `SHA256SUMS`.

`report.html` is listed under `missing` with its reason. The SHA-256 of each bundle's `SHA256SUMS` is anchored in `docs/day1/EVIDENCE_INDEX.md`.

## 6. Tests and quality gates (all executed locally on 2026-12-08)
| Gate | Result |
|---|---|
| `pytest` (full, incl. rootless Docker) | **299 passed, 0 failed, 0 skipped** (149 test functions, parametrized) in ~17 s |
| Cases by marker (a case can carry two markers) | unit 174 · integration 43 · security 92 · cli 23 · regression 9 · docker 8 |
| Coverage (coverage.py, statements + branches) | 87% total (`make test`) |
| `ruff check` / `ruff format --check` | clean / 48 files formatted |
| `mypy --strict` (pydantic plugin) | no issues, 29 source files |
| ShellCheck (5 scripts) + `docs/phase0/test_env_probe.sh` | clean · 24 passed, 0 failed |
| `build_matrices.py --check` | validation OK, files current |
| `git diff --check` | clean |
| `python -m build` + clean install | wheel + sdist built; wheel installed into a fresh venv; demo r3 all expected exit codes |
| G1 script (`DAY_01_EXECUTION_PLAN.md`) | run verbatim, `docs/day1/g1_verification_2026-12-08.txt` |
| Hosted CI (GitHub Actions) | **NOT RUN** — workflow written; push not approved (A9) |

Controlled negative verification:
- **Recorded in the demo transcript:**
  - tampered `metrics.csv` copy → exit 1;
  - `../escape` entry in `SHA256SUMS` → exit 1;
  - original bundle still verifies afterwards;
  - `!!python/object/apply` tag → exit 2;
  - unimplemented `EXP-060` → exit 2;
  - `../../etc/passwd` as ID → exit 2.
- **Covered by tests:**
  - unknown operations and fields;
  - aliases, duplicate keys, unsafe tags;
  - size, depth and node limits;
  - path traversal, symlink escapes, special files;
  - corrupt manifests and duplicate checksum lines;
  - root refusal;
  - interrupt mid-run (ERROR, cleanup still verified);
  - cleanup failure or leftovers (never PASS);
  - evidence write failure (ERROR);
  - output cap and timeout kill the whole process group.

## 7. Safety
- **Privilege**: no host `sudo` was used on Day 1. `run` and `cleanup` refuse root (exit 5), and preflight blocks root.
- **Docker**: no `docker` group membership; the rootful daemon was neither touched nor used.
- **Execution surface**:
  - YAML can only name allowlisted operations, with typed parameters;
  - the executor runs allowlisted programs by name, resolved on a fixed PATH;
  - argv only, with a minimal environment, mandatory timeouts and output caps;
  - each child runs in its own process group, and only ledgered groups are ever signalled.
- **Native writes**: confined to `$XDG_STATE_HOME/linuxforge/work/<run-id>/` and `./evidence/`.
  - The workspace is flat, accessed through a directory fd, and uses `O_NOFOLLOW`/`O_PATH`.
  - Only ledger entries are deleted; the marker is checked before stale cleanup.
- **Docker resources**: rootless context only, with endpoint and rootless mode verified before any use.
  - Ownership labels are applied.
  - Containers run with `--cap-drop ALL`, `no-new-privileges`, `--network none` by default, a read-only rootfs and pids/memory limits.
  - No privileged mode, host namespaces, mounts, devices or socket access.
  - Cleanup is label-scoped; there is no prune of any kind.
- **VM**:
  - files live only in `~/.local/share/linuxforge/vm/` (0700), with the verified base image read-only;
  - data disks are qcow2 files, and no host block device was touched;
  - SSH is forwarded on 127.0.0.1 only;
  - packages were installed inside the guest only;
  - no partitioning, LVM, RAID, LUKS or filesystem operation was performed.
- **Redaction**: hostname, user name, home path, host IPv4, link-local IPv6 and MACs are redacted in evidence and in every tracked record. A grep of all new tracked files found no identifiers.
- **Not touched**: PulseBridge, other projects, other WSL distributions, Windows configuration, host network/firewall/bootloader/accounts/services, udev rules and global caches. No unrelated Docker images were touched.

## 8. Docker readiness (rootless, PCR-04)
**Probed and reported by `doctor`:**

| Item | Value |
|---|---|
| Context | `rootless` → `unix:///run/user/1000/docker.sock` |
| Server | 29.1.3 |
| Security options | `seccomp`, `rootless`, `cgroupns` |
| cgroup | v2 / systemd |
| Compose | 2.40.3 |
| Daemon-reported limit support | memory, CPU CFS, pids |
| Unsupported | io.max, io.weight, cpuset |

**Enforcement observed** (`tests/docker/test_docker_enforcement.py`, separate from the smoke tests):

| Limit | Observation | Control |
|---|---|---|
| Memory 32 MiB, no swap | 96 MiB allocation → `OOMKilled=true`, exit 137 | 4 MiB allocation succeeds |
| pids 8 | `pids.max`=8; fork refused with "can't fork" | 30 children start with pids 64 |
| CPU 0.25 | `cpu.max`=`25000 100000`; `nr_throttled`>0 and <1 s of CPU used in a 2 s busy loop | — |
| `--network none` | only `lo`; outbound connection fails | — |
| Read-only rootfs | write to `/etc` denied | — |

**Not yet done:**
- no Docker experiment exists yet (Day 2);
- block-I/O throttling is unsupported and is never claimed (R-24);
- persistence across a WSL restart is unverified (R-25).

## 9. QEMU/KVM and Rocky VM readiness
**Host:** QEMU 10.2.1; `/dev/kvm` is `root:kvm` 0660 and opens O_RDWR; `doctor` reports it accessible.

**KVM `sgx` investigation:** the root cause is undetermined. The vendor tmpfiles and udev rules both specify group `kvm`, and the journal has no record of what assigned gid 993. The proposed persistent fix and its rollback, a oneshot unit, are in `ENVIRONMENT_READINESS.md` §10. They are **not applied** and need separate approval; I recommend re-checking after the next natural WSL restart (R-03).

**Image:** Rocky-9-GenericCloud-Base-9.9-20261112.0, verified by SHA-256 against the published CHECKSUM and by a good GPG signature from key `21CB 256A E16F C54C 6E65 2949 702D 426D 350D 275D` (TLS-anchored; no second-channel fingerprint check).

**Qualification** (`docs/day1/rocky_vm_qualification_2026-12-08.txt`):
1. The first boot failed: SeaBIOS skipped the virtio disk ("No bootable device"). QMP and a screendump proved KVM was executing guest code. Fixed with `bootindex=0` and `-boot strict=on` (D1-DEF-002).
2. The second boot worked. With 2 vCPU and 3 GiB, SSH was reachable after 44 s and cloud-init (NoCloud) completed without errors.

The guest then showed:
- Rocky Linux 9.9, kernel `5.14.0-741.22.1.el9_9.x86_64`, virtualization `kvm`;
- SELinux enabled, policy `targeted`, mode **enforcing**;
- firewalld installed in the guest, active and enabled, zone `public` with `ssh` allowed;
- data disks `LFDATA1`–`LFDATA3` at 1 GiB each, blank (`sudo blkid -p` rc=2);
- lvm2, mdadm, cryptsetup, parted, xfsprogs and e2fsprogs present;
- a clean guest poweroff, after which QEMU exited by itself and no QEMU process remained.

The instance is kept, powered off, for later days.

## 10. Defects
| ID | Severity | Found by | Description | Fix | Regression test |
|---|---|---|---|---|---|
| D1-DEF-001 | medium | unit test during development | Executor waited for the full timeout (and reported TIMEOUT) when the command exited but a background child kept its pipe open | Drain 0.25 s after the leader exits, then kill the group; `descendants_killed` flag | `test_background_descendant_is_killed_without_waiting_for_timeout` |
| D1-DEF-002 | medium | VM boot attempt 1 | SeaBIOS did not boot the virtio root disk of the GenericCloud image | Root disk `bootindex=0`, `-boot strict=on` | Recorded VM boot 2 (manual, `vm` class) |
| D1-DEF-003 | medium | first EXP-009 run (ERROR) | `Workspace.chmod` opened the file `O_RDONLY`, so a mode-0000 file could not be restored | `O_PATH|O_NOFOLLOW` descriptor + `/proc/self/fd` chmod | `test_chmod_can_restore_a_mode_0000_file`, `test_chmod_refuses_a_file_swapped_for_a_symlink` |
| D1-DEF-004 | low | review of the first VM check output | Data-disk "blank" check ran `blkid -p` without guest sudo, so "blank" was not evidence | Probe via guest `sudo -n blkid -p`, distinguishing rc 0/2/other | Re-run recorded; first output annotated as not evidence |

The failing runs and the failed boot are kept in the records; none was hidden or re-labelled.

## 11. G1 matrix (`ACCEPTANCE_CRITERIA.md` §3)
| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | `pip install -e .` into a fresh venv exits 0 | PASS | `docs/day1/g1_verification_2026-12-08.txt` |
| 2 | `--version` and `--help` exit 0 | PASS | same; `tests/cli/test_cli.py` |
| 3 | `linuxforge list` lists ≥3 valid definitions | PASS (EXP-001, 002, 009 implemented; 57 planned) | same; demo r3 |
| 4 | `linuxforge run EXP-001` exits 0 with PASS | PASS (`20261208T122701Z-6c86a538`) | same |
| 5 | Evidence has the MDP p.10 files; `verify-evidence` exits 0 | PASS with recorded exception: `report.html` deferred to Day 5 and listed in `manifest.json` `missing` with reason (EVD-014) | same; `EVIDENCE_INDEX.md` |
| 6 | Tampering one byte makes `verify-evidence` fail (test) | PASS | `tests/security/test_evidence_tamper.py`; demo r3 |
| 7 | Unknown op, unknown YAML field, traversal and `shell` strings rejected (tests) | PASS | `tests/unit/test_yaml_and_schema.py`, `tests/security/` |
| 8 | `pytest` ≥25 passing, 0 failing | PASS (299 / 0) | same |

## 12. Decision
**Engineering G1: PASS.** I recommend that the owner accept G1, with these open items:
1. Codex review of `day1/core` before it is merged to `main` with `--no-ff`.
2. Hosted CI has not run; it needs push approval, which is not requested here.
3. `requirements.lock` has been validated only on CPython 3.14.4 (R-28).
4. Persistence of rootless Docker and of `/dev/kvm` across a WSL restart is unverified (R-25, R-03).
5. `report.html` is deferred to Day 5.

Day 2 has **not** been started.

## 13. Day 2 handover
Plan: `DAY_02_EXECUTION_PLAN.md`; Day 2 goal is gate G2.

To start:
1. Get owner acceptance of G1 and the Codex review.
2. Merge `day1/core` to `main` with `--no-ff`.
3. Branch `day2/system`.
4. Validate the lock on 3.12 and 3.13.

Then implement history and suites, the storage-target parameter type, the class A system and file experiments, the first rootless-Docker experiments, ≥15 Bash scripts and the VM storage guide draft. No destructive VM storage work happens without the safety gate and owner authorization.

Useful commands: `make check`, `make demo`, `bash scripts/vm_rocky_qualify.sh boot|check|shutdown`, `linuxforge doctor`.

## 14. Final qualification (2026-12-08, after the owner's continuous-execution mandate)
The owner withdrew the Codex review and made Claude Code the sole engineering agent. This section is a **separate
internal self-review pass** of the Day 1 candidate; it is not an independent external audit.

### 14.1 Repository integrity
| Item | Value |
|---|---|
| Baseline (`main`) | `6826351ca32ddb7193265ed51f8a308b17d02b3c` (unchanged) |
| Original candidate | `28e6a4769e60cbc03b7134608256607e7e6bb212`, tree `9486d8e7f97c5f330300e93f0feac902f556b504`; preserved as local branch `day1/candidate-g1` |
| Ancestry | `main` is an ancestor of the candidate; 12 commits `main..day1/core` |
| Identity | repository-local `user.name`/`user.email` as approved; global config untouched |
| Tracked content | 101 files before the corrections below; no PDF, key, image, credential or evidence bundle tracked; PDF checksums OK |

### 14.2 The 16 Day-1-planned requirements that were not VERIFIED
| ID | Requirement | Classification | Disposition |
|---|---|---|---|
| SUB-S01 | Core orchestration roll-up | Legitimately later | CORE-004/015/016 are D2 |
| SUB-S12 | Evidence contract roll-up | Legitimately later | EVD-008…011, 015 are D5 (report.html, history, publication) |
| PKG-01 | Repository layout (MDP p.14) | Partially implemented by design | Layout grows with real files (no empty scaffolding). Module-level note: handlers live in `operations/<domain>.py`, evidence in `evidence/` (ARCHITECTURE.md §7). Final review D6 |
| PKG-09 | Apache-2.0 licence | Documentation/process; already satisfied | `LICENSE`; status DONE is correct |
| PKG-11 | pyproject, lock, compose.yaml, Makefile | Partially implemented | `compose.yaml` is Day 3 lab work |
| SAFE-03 | Docker owned resources only | Implemented, tested for the Day 1 backend | Re-verified with the Day 3 lab |
| SAFE-04 | Never change host boot/accounts/firewall/routing/disks/services | Campaign-wide rule | Holds for every handler (allowlist tests); re-reviewed at G6 |
| SAFE-06 | Legacy protocols isolated | Legitimately later (D3) | No Day 1 code path exposes a service |
| SAFE-09 | Redaction, HTML escaping, checksums | Partially implemented | Redaction + checksums verified; HTML escaping is D5 |
| SAFE-10 | Educational, not a hardened sandbox | Documentation | Final wording in README/LIMITATIONS (D6) |
| SAFE-12 | Stop when ownership/isolation unproven | Campaign-wide rule | Tested for workspace/cleanup; extends to storage guard (D2) |
| SAFE-13 | Human approval for privileged/destructive actions | Process | Approvals recorded in the tracker |
| SAFE-14 | Local CA, never disable TLS verification | Legitimately later (D3) | No Day 1 TLS code path |
| SAFE-15 | No push/publish without authorization | Process | Nothing pushed, tagged or published |
| SAFE-16 | Container checks ≠ host SELinux enforcement | Legitimately later (D4) | `doctor` already separates support from enforcement |
| GATE-G1 | G1 gate | Process | DONE after this qualification |

None is missing mandatory Day 1 functionality needed for G1. Matrix updated through the generator.

### 14.3 Defects found in this pass
| ID | Severity | Defect | Fix | Regression test |
|---|---|---|---|---|
| D1-DEF-005 | medium | `doctor` listed a PASS bundle as "previously verified" even if the experiment definition or tool version had changed since the run, so old evidence could vouch for changed code | `VerifiedRun` carries the recorded definition checksum, tool version and commit; `doctor` marks the entry `limited` with `STALE: …` when they differ | `tests/cli/test_cli.py::test_doctor_marks_evidence_stale_when_definition_changes`, `tests/unit/test_capabilities_catalogue.py::test_staleness_reasons` |
| D1-DEF-006 | medium | A deeply nested YAML document within the 64 KiB limit (e.g. 30 000 `[`) crashed PyYAML's recursive composer with `RecursionError` instead of a clean definition error | Depth is bounded on the iterative event stream before composition | `tests/unit/test_yaml_and_schema.py::test_deep_nesting_within_size_limit_is_rejected_not_crashed` |

Historical defects D1-DEF-001…004 were re-checked: each fix addresses the root cause and has a regression test or a
corrected re-run record. The Rocky VM was not re-provisioned.

### 14.4 Review results
- **Safety source review.** Covered the YAML loader (tags, merge keys, aliases, duplicate keys, nesting), the
  registry, the executor, the workspace and the evidence code. Only D1-DEF-006 was found.
- **Evidence.**
  - The four Day 1 bundles pass `verify-evidence`, and none contains the host name, the username's home path or a
    host IPv4 address.
  - The tamper suite covers modification, missing files, unlisted files, duplicate entries, `../` and absolute
    paths, symlinks, subdirectories and invalid metadata.
- **`report.html`.** Its deferral to Day 5 stays. G1 check 5 accepts an explicit missing-evidence record (EVD-014),
  and verification is not weakened.
- **Python compatibility (R-28 closed).** `scripts/python_compat.sh` was run on CPython 3.12.16, 3.13.18 and 3.14.4.
  - The 3.12 and 3.13 interpreters are uv-managed and live in `~/.local/share/linuxforge/python/`.
  - For each version it creates a fresh venv, installs the lock and the wheel, and runs `pip check`, `--version`
    and `--help`. It then runs 291 non-Docker tests against the installed package, plus EXP-001/002/009 PASS with
    evidence verified.
  - All three PASS. Record: `docs/day1/python_compat_2026-12-08.txt`.
- **Docker.**
  - The OOM verdict comes from the container's `State.OOMKilled`, not from exit 137 alone.
  - The rootful endpoint is refused (test).
  - The argv cannot express privileged mode, host namespaces or mounts (test).
  - Disk I/O limits remain unsupported.
- **Rocky VM.**
  - The base image SHA-256 `4f88f420…d50e` still equals Rocky's published CHECKSUM. The file is mode 0444 and used
    only as a backing file.
  - Data disks are identified by serial LFDATA1–3 plus their 1 GiB size, and are blank by `sudo blkid -p`.
  - Guest readiness is not counted as any storage or SELinux experiment.

### 14.5 Final test run
`make check` exit 0:
- ruff, format, mypy --strict, ShellCheck (now including `scripts/python_compat.sh`), the shell regression script
  24/24, and `build_matrices.py --check`;
- pytest **303 collected / 303 passed / 0 failed / 0 skipped / 0 deselected**, coverage 87%;
- by marker: unit 177, integration 43, security 92, cli 24, regression 9, docker 8 (markers overlap);
- `git diff --check`.

### 14.6 G1 decision
All eight G1 checks are re-confirmed PASS on the corrected candidate. The `report.html` deferral is recorded.
**G1 PASS** (re-run record `docs/day1/g1_verification_2026-12-08_final.txt`) — integrated into `main` locally under the owner's 2026-12-08 authorization.
