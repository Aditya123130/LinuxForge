# Reviewer instructions

## 1. Verify you have the exact source

**What you receive.** The owner sends a handover kit, separately from any repository access:

| File | Inside the ZIP? | Purpose |
|---|---|---|
| `LinuxForge_1.0.0_Independent_Review_Source.zip` | (the archive) | The source: a `git archive` of one commit |
| `LinuxForge_1.0.0_Independent_Review_Source.zip.sha256` | no | The archive's SHA-256. Compare it with the value the owner gives you through a second channel |
| `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` | no | Commit, tree, archive SHA-256, and wheel and sdist hashes, written after the archive was built |
| `review_archive_manifest.txt` | no | The archive builder's own verification output |
| `HANDOVER_SHA256SUMS` | no | SHA-256 of the four files above |

An archive cannot contain its own hash, so the last three files are outside it by design (LF-REV-004). You can verify the source **without them**, using only the ZIP and the SHA-256 the owner tells you.

1. Check the archive hash:
   ```bash
   sha256sum LinuxForge_1.0.0_Independent_Review_Source.zip
   ```
   Compare the output with the owner's value and with the `.sha256` file. If you have the whole kit, you can also run `sha256sum -c HANDOVER_SHA256SUMS`.
2. Read the commit the archive was made from. The ZIP comment holds the full commit hash:
   ```bash
   unzip -z LinuxForge_1.0.0_Independent_Review_Source.zip
   ```
3. Extract it and reconstruct the git tree hash from the contents. No history is needed:
   ```bash
   unzip -q LinuxForge_1.0.0_Independent_Review_Source.zip -d review && cd review/LinuxForge-1.0.0
   git init -q && git add -A -f && git write-tree
   ```
   The printed tree hash must equal the tree in `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md`, or the one the owner states. Then remove the temporary repository with `rm -rf .git`.
4. If you were given repository access instead, check out that commit. Confirm that `git rev-parse HEAD` and `git rev-parse HEAD^{tree}` match, and that `git status --short` is empty.

Record the commit hash (and the tree hash) on every finding and in the attestation. A conclusion about any other revision does not count.

## 2. Environment

The code was developed and verified on Ubuntu 26.04 under WSL2, with CPython 3.14 and rootless Docker. Any Linux machine with Python 3.12 or later can run the non-Docker tests.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/pip install -e . --no-deps
```

`make check` runs lint, mypy, ShellCheck, the matrix check and the tests.

| Command | What it needs | What it runs |
|---|---|---|
| `make test-fast` | Python only | Everything except Docker; about 1,114 tests |
| `make test-docker` | Rootless Docker (context `rootless`) | 37 tests |
| `make test-browser` | `playwright install chromium` (a download) | 26 tests; without Chromium they skip with a reason |

## 3. What is safe to run

| Class | Examples | Safe on a reviewer's workstation? |
|---|---|---|
| **Unit, security, regression and CLI tests** (`-m "not docker and not vm"`) | Hostile parameters, evidence tampering, report escaping, schema | **Yes.** They use temporary directories and touch nothing outside them |
| **Native experiments** (`linuxforge run EXP-001`) | Read-only inspection or an owned temporary workspace | **Yes.** They refuse to run as root and never use sudo |
| **Docker tests and lab experiments** (`make test-docker`, `linuxforge lab up`) | Rootless containers on 127.0.0.1 only | **Environment-specific.** Requires rootless Docker. LinuxForge refuses the rootful daemon. Creates labelled containers, images and two networks, all removed by `lab down` |
| **Fault scenarios** (`linuxforge fault FLT-01`) | Stops a lab container, a process or a file *that LinuxForge created* | Environment-specific (FLT-01 and FLT-10 need the lab); not destructive to the host |
| **VM, storage, SELinux and firewall guides** | Rocky VM, LVM, RAID, LUKS | **Do not run.** They are not automated in 1.0 (DOCUMENTED or DEMONSTRATED only). Nothing in the review requires them |

Never run LinuxForge as root, and never point it at a system you do not own. No test needs network access beyond package installation.

## 4. Recording findings

- **Where.** Use `REVIEW_FINDINGS.csv`, one row per finding. Use `A11` or `A18` in the `review` column.
- **Severity.**
  - **Critical:** host compromise or data loss outside LinuxForge's own resources.
  - **High:** a security control can be bypassed, or a false PASS is reported.
  - **Medium:** a control is weakened or a result misleads.
  - **Low:** hardening or clarity.
- **Each finding needs:**
  - the commit;
  - the file and line;
  - reproduction steps;
  - expected versus observed behaviour.
- **After your review.** The owner and engineer will reproduce each finding, correct the confirmed ones with a regression test, and give you the correction commit to re-inspect. You decide whether a finding is closed.

## 5. Concluding

Fill in `REVIEWER_ATTESTATION_TEMPLATE.md`. Your conclusion must cover:
- your identity and qualification;
- the date;
- the exact commit;
- what you actually examined;
- what you did not examine;
- your verdict.

A signature alone is not a review. A11 and A18 stay CONDITION until a conclusion exists and every blocking finding is closed.
