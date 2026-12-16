# LinuxForge 1.0.0: closure of the A11/A18 AI-assisted review findings (LF-REV-001..004)

- **Date:** 2026-12-09.
- **Engineering agent:** Claude Code, the sole engineering agent (owner decision A10). Codex was not involved.
- **Reviewed source:** the 1.0.0 review archive of commit `ce6235a` (tree `44ae2e58…`, archive SHA-256 `0fecc24d…`).
- **Corrected and requalified source:** G7 r3 on the clean `a4366b7`.

## What this review is, and is not

The owner supplied a separate **AI-assisted** source review of the 1.0.0 archive. It has three input files. They are kept local in `review_inputs/`, which is git-ignored, and they are **not** in any build or in the review archive.

| File | SHA-256 |
|---|---|
| `LinuxForge_A11_A18_AI_Assisted_Review_2026-12-09.md` | `8da9a5a4a83f91c8b18646e4a6a585601c448cd94638934024f35559388e5c62` |
| `LinuxForge_A11_A18_Review_Findings.csv` | `01608e134d33bfb5283ad631998db9beac0c507522f90b4d575588eda8898625` |
| `LinuxForge_A11_A18_Claude_Correction_Prompt(1).txt` | `d087ea806bfe24fa00fe37f5345c8b7209d1f2dc15be7cd16f65b71331ecb97f` |

This review is **not** the independent human review that A11 and A18 require (Option B). The review's own text says that no human reviewer has completed or signed the checklists. The fixes and tests below do **not** turn A11 or A18 into PASS. Both remain **CONDITION** until a human reviewer examines the new archive. Nothing in `docs/release/human_review/` has been pre-filled.

## Summary

| ID | Proposed severity | Assessed severity | Reproduced | Root cause | Fix | Regression tests | Before fix | After fix | Status |
|---|---|---|---|---|---|---|---|---|---|
| LF-REV-001 | High | **High** (agreed) | Yes | Blocking stdin write before the deadline loop | `15e9c6b` | `tests/regression/test_executor_stdin_deadline.py` (7) | 3 failed (the hang cases), 4 passed | 7 passed | CLOSED |
| LF-REV-002 | High | **High** (agreed; false-PASS rubric) | Yes, and the same flaw in `not_contains` | The negative check was computed as the negation of a type-guarded match | `d1b077e` | `tests/regression/test_negative_checks_type_mismatch.py` (26) | 15 failed, 11 passed | 26 passed | CLOSED |
| LF-REV-003 | Medium | **Medium** (agreed) | Yes, deterministically | Check-then-act: `os.stat` and then a plain `os.rename` | `0228443` | `tests/regression/test_workspace_rename_noreplace.py` (9) | 7 failed, 2 passed | 9 passed | CLOSED |
| LF-REV-005 | Medium | **Medium** (agreed) | Yes: `not_contains` with `"abc"` and 5 passed | The same negated type-guarded test as LF-REV-002 | `d1b077e` (with LF-REV-002) | `tests/regression/test_negative_checks_type_mismatch.py` (`not_contains` cases) | Included in the 15 failures | Pass; re-checked on `bb5378a` | CLOSED |
| LF-REV-004 | Low | **Low** (agreed; documentation) | Yes | The kit pointed to records that are written after the archive | `e6ca7e5` | ZIP-only verification procedure; handover kit with `HANDOVER_SHA256SUMS` | n/a | Tree reconstruction checked | CLOSED |

The "before fix" figures come from running each new test file against the pre-fix module. For LF-REV-003, the module file was stashed and the tests were run against the old version. The tests that pass before the fix are preservation tests. They check that behaviour which must not change still holds.

## LF-REV-001: a non-reading child could stall the executor past its timeout

**Reproduction.**
- Pipes were forced to 4 KiB with `pipesize=4096`, and `F_GETPIPE_SZ` confirmed the size.
- The child was `sleep 3`, given 60,000 bytes of stdin and `timeout=0.2`.
- On the old code the call had not returned when a 2-second watchdog killed it.
- After the fix it returns in 0.20 s, with `timed_out=True` and rc −15.

**Root cause.** `BoundedExecutor.run` wrote all of `stdin_data` with one blocking write before entering its selector loop. `MAX_STDIN = 60 KiB` assumed a 64 KiB pipe. That assumption fails when a pipe is smaller, for example when the per-user pipe-buffer quota is exhausted.

**Fix.**
- stdin is set non-blocking and registered in the same selector as stdout and stderr, under the same monotonic deadline.
- Partial writes continue on the next readiness event.
- EPIPE means the child closed its input or exited. The rest of the input is discarded, as before.
- All three pipes are closed in `finally`.
- The process-group termination is unchanged.
- `MAX_STDIN` remains an input bound only.

**Tests** (4 KiB pipes, each under a `pytest-timeout` watchdog):
- a non-reading child;
- 60 KiB through partial writes, checked with `sha256sum`;
- output on all streams before any input is read, which must not deadlock;
- a child that exits without reading (EPIPE);
- whole-group termination while input is pending;
- a `docker cp`-style tar stream;
- empty input.

These tests do not rely on the assumed 64 KiB capacity, as the correction prompt required. Each one forces a pipe smaller than the input.

**Docker credential transfer.** This uses the same path (`docker cp` with a tar stream on stdin). `LabEnvironment` copies the lab keys and certificates into the containers as a root-owned tar on stdin. It is covered by the tar-stream test, by the Docker suite inside G7 r3 `make check`, by the two G7 r3 `lab up` cycles, and by the `lab up` before the LAMP probes. Every one of them installed the credentials.

## LF-REV-002: `not_equals` passed on incompatible types

**Reproduction.** These all passed on the old code:
- `not_equals` with observed `"OK"` and expected `5`;
- `not_equals` with `True` and `1`;
- `not_contains` with `"abc"` and `5`.

A mandatory check of this kind could therefore turn a run into PASS.

**Root cause.** The negative operators returned `not (same_kind and observed == expected)`. A type mismatch made the inner expression false, so the outer one became true. The module's own rule was that a type mismatch is never success. The same pass found the same shape in `not_contains`.

**Fix.** One `_same_kind` rule now governs every comparison:
- Values are comparable if they have the same type, or if both are int/float. bool is never a number.
- `equals`, `not_equals`, `contains` and `not_contains` all fail with "type mismatch" otherwise. This also applies to `expected_ref`.
- List membership uses the same int/float rule.

**Catalogue impact: none.**
- FLT-02 compares a pid with a pid, and FLT-07 compares SHA-256 strings.
- Every `not_contains` in the catalogue (EXP-006, 008, 013, 035 and 048) compares strings with strings or lists of strings.
- `run --all` gave 36/36 PASS and the 5 faults gave 5/5 PASS in G7 r3.

**Tests.**
- Parametrized incompatible cases (int/str, bool/int, str/list item, and others) fail.
- Valid int/float comparisons keep their meaning.
- An `expected_ref` mismatch fails.
- Four real runs with a mandatory mismatched negative check now finish **FAIL**; before the fix they finished PASS.
- A valid `not_equals 41.5` still finishes PASS.

So a failed mandatory assertion cannot produce a successful run. The precedence in `worst()` and FIN-DEF-002 (a mandatory check is required) cover the rest of that guarantee.

## LF-REV-003: workspace rename could replace a file created after the check

**Reproduction.** `os.stat` was wrapped so that a foreign file appears right after the destination check. The old code then reported success, and the foreign file's content was replaced by the run's file.

**Root cause.** Check-then-act. The workspace is a 0700 directory, so this race needs a same-user process. It cannot modify host files outside the workspace, but it breaks the invariant that LinuxForge never replaces an entry it did not create.

**Fix.**
- `rename_noreplace()` calls `renameat2(src_dir_fd, src, dst_dir_fd, dst, RENAME_NOREPLACE)` through libc. The kernel checks and renames in one step.
- EEXIST keeps the old refusal message.
- There is deliberately **no** fallback to a replacing rename. With no `renameat2` in libc, or a filesystem that answers EINVAL, ENOSYS or EOPNOTSUPP, the rename is refused.
- Other errors propagate.
- The ledger is updated only after a successful rename.
- Descriptor-relative paths, confinement, symlink protection and cleanup are unchanged.

**Tests.**
- A deterministic race: the foreign file is planted at the last instant before the mutating call (`os.rename` in the old code, `renameat2` in the new one). The rename must be refused, the foreign content must be intact, the source must not move, and the ledger must be unchanged.
- A dangling symlink at the destination is refused and not followed.
- A directory rename carries its children in the ledger.
- Refusal when `renameat2` is unavailable, and for each of the three "unsupported" errnos.
- Other errors propagate.
- `renameat2` is present on the release platform (glibc 2.43).

**Real filesystem.** EXP-006 and EXP-048 PASS in the ext4 state directory. `run --all` passed in G7 r3.

## LF-REV-004: the review kit referenced files that were not in the archive

**Root cause.** `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` and `review_archive_manifest.txt` name the archive's SHA-256. They are written after the archive is built, so they cannot be inside it.

**Fix.** No circular dependency was created. Nothing inside the archive names the archive's hash.
- `REVIEWER_INSTRUCTIONS.md` §1 now verifies the source **from the ZIP alone**:
  - the SHA-256 comes out of band;
  - the ZIP comment is the full commit hash;
  - `git init && git add -A -f && git write-tree` on the extracted tree reconstructs the git tree hash. This was checked: it reproduces `44ae2e5821140b297b327c02fc8724e6e6cd0fbf` for the previous archive.
- The two post-archive records travel as separate attachments in a handover kit. `scripts/review_archive.sh --kit OUT_DIR` refuses to build the kit unless both records name the ZIP's actual SHA-256, and writes `HANDOVER_SHA256SUMS`.
- `README.md`, `docs/release/human_review/FINAL_SECURITY_REVIEW_HANDOVER.md` and `docs/release/human_review/FINAL_CODE_REVIEW_HANDOVER.md` describe the kit.

## Sandbox observations re-checked in the qualified environment

The review reported three effects from its own sandbox, without classifying them as defects. Each was re-checked on the release host: Ubuntu 26.04 under WSL2, PID 1 is systemd, running as an unprivileged user.

| Observation in the review sandbox | Result here | Classification |
|---|---|---|
| One integration test refused to run as root | By design: LinuxForge refuses root (SAFE-01) | Not a defect |
| Two process-group cleanup tests reported groups that were not reaped | `tests/unit/test_executor.py` plus the new stdin tests: 32/32 passed in **20 of 20** repeated runs. Orphaned grandchildren are reparented to an init that reaps them. A sandbox whose PID 1 does not reap leaves zombies, and `killpg(pgid, 0)` still sees zombies | Environment-specific, not a LinuxForge defect. Stated as a limitation: an init that reaps orphans is required |
| The PKI tests could not find `ssh-keygen` | `/usr/bin/ssh-keygen` is present; `tests/unit/test_lab_package.py` 34/34 passed | Environment-specific: the lab runs the host's `openssl` and `ssh-keygen` with fixed argv (`DAY_03_EXECUTION_PLAN.md`); OpenSSH client tools are a host prerequisite of the lab |

## Fresh requalification of the corrected source

The historical 1,154-test run does not certify the modified code. Everything below was run fresh after the corrections.

| Check | Source | Result | Record |
|---|---|---|---|
| `make check` (ruff, format, mypy, ShellCheck, matrix check, full pytest including 37 Docker and 26 Chromium tests) inside G7 r3 | `a4366b7`, clean | **1,196 passed, 0 failed, 0 skipped** | `docs/release/final/g7_verification_1.0.0_2026-12-09_r3.txt` |
| Coverage (full suite) | `a4366b7` | 1,196 passed; line **95.80%** (5,953/6,214), branch **90.45%** (1,610/1,780) | `docs/release/final/coverage_1.0.0_2026-12-09_r3.txt` |
| Python 3.12.16 / 3.13.18 / 3.14.4 (installed wheel, non-Docker suite) | `9e6ebd5` (the same code as `a4366b7`) | 1,138 passed and 21 structural skips on each; PASS | `docs/release/final/python_compat_1.0.0_2026-12-09_r3.txt` |
| README quick start, fresh clone | `9e6ebd5` | 12/12 commands exit 0 | `docs/release/final/quickstart_1.0.0_2026-12-09_r3.txt` |
| Wheel and sdist built twice | `a4366b7` | Byte-identical; wheel `fa25afd0…`, sdist `9d9feb05…` | G7 r3 A01; `docs/release/SHA256SUMS` |
| Experiments | `a4366b7` | `run --all` 36/36 PASS, no residue | G7 r3 A05 |
| Faults and recovery | `a4366b7` | FLT-01, 02, 06, 07 and 10: 5/5 PASS, detected and recovered, no empty REC fields | G7 r3 A05/A06 |
| Docker lab | `a4366b7` | 2 down/up cycles; 5 containers each; DB healthy; ports on 127.0.0.1 only | G7 r3 A04 |
| LAMP | `a4366b7` | EXP-034 and EXP-035 PASS; 12/12 manual negative probes as expected; both bundles verify; `lab down` verified clean | `docs/release/human_review/SECURITY_TEST_EVIDENCE.md` §3 |
| Evidence integrity | `a4366b7` | 13 tracked bundles and campaigns verify; tampered copy rejected | G7 r3 A12 |
| G7 | `a4366b7`, clean | **16 PASS, 4 CONDITION (A11, A18, A19, A20), 0 FAIL** | `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv` |

**LF-REV-005.** The owner's final correction brief listed the `not_contains` flaw as a separate finding, LF-REV-005 (Medium). It had already been found and fixed in the LF-REV-002 pass (`d1b077e`), and it is now registered under that ID.

## Defect register

`docs/traceability/DEFECT_CLOSURE_MATRIX.csv` gained four rows under the review's IDs, and every existing row is unchanged. The register now holds **61 defects, all CLOSED** (with LF-REV-005): 0 Critical, 6 High, 20 Medium, 2 Low-Medium and 33 Low.

## Remaining limitations and review blockers

- **A11 and A18 remain CONDITION.** An independent human reviewer must examine the **new** review archive. `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` gives its commit, tree and SHA-256, and the reviewer receives it in the handover kit. Conclusions about the earlier archive (`ce6235a`) do not carry over.
- **A19 and A20** are the student's and presenter's to complete.
- Workspace renames need `renameat2(RENAME_NOREPLACE)`: glibc 2.28 or later, on ext4, tmpfs, xfs, btrfs or a similar filesystem. Elsewhere renames are refused.
- Process-group cleanup assumes an init that reaps orphaned processes. This is standard on systemd and on Docker with `--init`.
- No push, tag, publication or GitHub release has been made.
