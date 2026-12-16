# Guarded publication walkthrough (NOT executed)

**Progress (2026-12-09).** Steps 0a-6 are done:
- `main` was pushed to the empty repository (no force) at `5d789cd`.
- The repository was made public on the owner's authorization.
- Hosted CI passed on 3.12, 3.13 and 3.14 (https://github.com/Aditya123130/LinuxForge/actions/runs/48352873833).

Final artifact hashes are now in `docs/release/SHA256SUMS` and `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md`; the `fa25afd0…`/`9d9feb05…` values below are superseded. Steps 7-8 (tag and release) wait for A11 and A18.

**Who runs it.** The owner, by hand. The engineering agent has not executed any step that changes a remote, and will not do so without explicit, per-step authorization (CLAUDE.md, A9).

**Marking.**
- ⛔ marks a remote mutation. It needs your explicit authorization at the time you run it.
- 🔎 marks a read-only check.

**Stop rule.** If any check does not match its expected result, stop. Do not continue "to see what happens".

## 0. Preconditions: all must be true before step 3

| # | Gate | Where to check | Required |
|---|---|---|---|
| P1 | A01-A10, A12-A17 | `docs/release/qualification/FINAL_ACCEPTANCE_MATRIX.csv` | PASS (true today) |
| P2 | A11 and A18 | Completed `docs/release/human_review/HUMAN_REVIEW_RESULT_FORM.md` from the independent reviewer | Reviewer's decision recorded by the owner; no Critical or High finding open |
| P3 | Any reviewer finding corrected | New commit + `bash scripts/g7_verify.sh` on it | G7 with no FAIL on the corrected commit; then rebuild the artifacts (`docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md` changes) |
| P4 | A19 and A20 | `docs/release/ACADEMIC_SCOPE.md` | Your own decision. They are not release blockers (A01-A18 are), but you decide whether to release before them |
| P5 | Public presentation items | `docs/release/qualification/FINAL_RELEASE_GATE_STATUS.md` §3 | Each one resolved or consciously accepted |
| P6 | Release decision | `docs/release/qualification/RELEASE_ACCEPTANCE.md` | Your GO or CONDITIONAL GO recorded in writing |

## 0a. Pre-publication documentation commit (local; your decision)

Some public-facing documents still say "not tagged, pushed or published", or carry release-candidate figures (`docs/release/qualification/FINAL_RELEASE_GATE_STATUS.md` §3):
- the `README.md` banner and its test table;
- the `docs/release/release-notes.md` status line;
- the `CHANGELOG.md` heading.

If you change them, do it in **one documentation commit before step 1**, and know the consequences:

1. **The packages change.** `pyproject.toml` has `readme = "README.md"`, and the sdist contains `README.md`, `CHANGELOG.md`, `docs/limitations.md` and `SECURITY.md`. Editing any of them changes the wheel or sdist hash. Rebuild twice, confirm the two builds are identical, and record the new hashes:

   ```bash
   make clean && .venv/bin/python -m build && sha256sum dist/* > /tmp/b1 && make clean && .venv/bin/python -m build && sha256sum dist/* | diff - /tmp/b1 && echo identical
   ```

   The SBOM is generated from `requirements.lock` and is unaffected, so keep it. Then rewrite the wheel and sdist lines of `docs/release/SHA256SUMS`, keeping the header format and update `docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md`. The **code** qualification still stands while the code-path diff (step 1) is empty. The step 2 hashes become the new ones.
2. **A16 is tied to the README hash.** Re-run the quick start and commit the record:

   ```bash
   bash scripts/quickstart_check.sh | sed "s#$HOME#<home>#g" > docs/release/final/quickstart_1.0.0_<date>_r4.txt
   ```
3. **Reviews still apply.** The reviewed archive (`4b0f4a0`) then differs from the release commit in documents only. Show this to the reviewer with the step 1 diff.

## 1. 🔎 Local state

```bash
git status --short
```
Expected: no output. The git-ignored `review_inputs/`, `dist/`, `evidence/` and the PDFs are not listed.

```bash
git rev-parse HEAD main day7/release
```
Expected: three identical hashes. Write it down as `RELEASE_COMMIT`.

```bash
git diff --stat a4366b7 RELEASE_COMMIT -- src tests scripts laboratories experiments pyproject.toml requirements.lock Makefile .github
```
Expected: no output. If anything is printed, P3 applies.

```bash
git ls-files | grep -iE 'review_inputs|\.pdf$|\.zip$|Zone\.Identifier'
```
Expected: no output.

```bash
git grep -nIE "$(id -un)|$(hostname)"
```
Expected: no output (true on 2026-12-09). The repository origin URL in `CONTRIBUTING.md` and two Phase 0 records names your GitHub account. It is kept by your decision, and this check does not match it.

## 2. 🔎 Artifact identity

```bash
sha256sum -c docs/release/SHA256SUMS
```
Expected: 3 × OK.

```bash
tmp=$(mktemp -d) && git clone -q . "$tmp/c" && git -C "$tmp/c" checkout -q RELEASE_COMMIT && .venv/bin/python -m build --outdir "$tmp/d" "$tmp/c" >/dev/null && sha256sum "$tmp"/d/*
```
Expected: the hashes in `docs/release/SHA256SUMS`. Without step 0a these are:
- wheel `fa25afd0d02774cff491254ff7dc41c169f33e04f654bb06db7728814d71b83b`;
- sdist `9d9feb05db1ccb3b479db2e79f3014f714ff735ae9e30ac62f2bf7126747c24e`.

This held for `3a7a0f5` on 2026-12-09 (`docs/release/qualification/RELEASE_IDENTITY_VERIFICATION.md`).

## 3. 🔎 The intended GitHub repository

```bash
git remote -v
```
Expected: `origin` is your intended repository, over HTTPS or SSH.

```bash
gh repo view --json nameWithOwner,visibility,defaultBranchRef,isEmpty
```
- Expected: the intended owner and name. Note the visibility: it is **not changed** by this walkthrough.
- If `isEmpty` is true, the first push creates `main`.
- If it is not empty, go to step 4.

```bash
gh auth status
```
Expected: logged in as the intended account, not an organization token you did not mean to use.

## 4. 🔎 Remote branch comparison

```bash
git fetch origin --prune
```
This is read-only for the remote; it only updates local tracking refs.

```bash
git branch -r
```

```bash
git log --oneline origin/main..main | wc -l
```

```bash
git log --oneline main..origin/main
```

Expected for the second command: **no output**. Remote commits that are missing locally mean someone else pushed: stop and reconcile by hand. Never force-push.

```bash
git ls-remote --tags origin v1.0.0
```
Expected: no output, meaning the tag does not exist remotely yet.

## 5. ⛔ Publish the branch (first remote mutation)

You authorize this explicitly at the time you run it.

```bash
git push origin main
```

Never use `--force` or `--mirror`, and do not push `review_inputs`, `dist` or any other branch unless you decide to.

```bash
git ls-remote origin refs/heads/main
```
Expected: `RELEASE_COMMIT`.

## 6. 🔎 Hosted CI: before you tag

```bash
gh run list --branch main --limit 5
```

```bash
gh run watch <run-id>
```
Expected: the `ci` workflow passes on 3.12, 3.13 and 3.14. Docker tests skip on hosted runners by design (`LINUXFORGE_SKIP_DOCKER`).

If CI fails, **do not tag**:
1. Report the log.
2. Any fix is a new commit.
3. Re-run P3, then repeat from step 1.

Record the run URL. A15 then has hosted evidence in addition to the stated limitation.

## 7. ⛔ Create and push the tag

```bash
git tag -a v1.0.0 RELEASE_COMMIT -m "LinuxForge 1.0.0"
```

```bash
git show --no-patch v1.0.0
```

```bash
git push origin v1.0.0
```

Push the tag by name only, never with `--tags`. Signing (`-s`) is optional and needs a key you control.

## 8. ⛔ Create the GitHub release and attach the assets

```bash
gh release create v1.0.0 --verify-tag --draft --title "LinuxForge 1.0.0" --notes-file docs/release/release-notes.md dist/linuxforge-1.0.0-py3-none-any.whl dist/linuxforge-1.0.0.tar.gz docs/release/SHA256SUMS docs/release/sbom.cdx.json
```

- It is created as a **draft**. Review it on GitHub before publishing it with `gh release edit v1.0.0 --draft=false` (⛔).
- **Do not attach the review ZIP or the handover kit** unless you decide to publish them; they are review material.
- The status-line updates belong in the documentation commit of step 0a, **before step 1**, not here.

```bash
gh release view v1.0.0 --json assets --jq '.assets[].name'
```
Expected: the 4 files.

```bash
gh release download v1.0.0 -D /tmp/rel && (cd /tmp/rel && sha256sum linuxforge-1.0.0-py3-none-any.whl linuxforge-1.0.0.tar.gz)
```
Expected: the hashes from step 2.

## 9. 🔎 Fresh-clone installation verification

```bash
tmp=$(mktemp -d) && git clone -q --branch v1.0.0 <repository URL> "$tmp/lf" && cd "$tmp/lf" && git rev-parse HEAD
```
Expected: `RELEASE_COMMIT`.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.lock && .venv/bin/pip install -e . --no-deps && .venv/bin/linuxforge --version && .venv/bin/linuxforge run EXP-001
```
Expected: `1.0.0` and PASS.

```bash
bash scripts/quickstart_check.sh
```
Run this from your working repository. Expected: `QUICK START RESULT: every README command exit 0`.

## 10. Afterwards

- Record the release commit, tag, CI run URL and asset hashes in `docs/release/qualification/RELEASE_ACCEPTANCE.md` and `docs/history/development/PROGRESS_TRACKER.md`.
- Visibility, repository settings (for example private vulnerability reporting, which `SECURITY.md` relies on) and any package-index upload are **separate decisions**. This walkthrough performs none of them.
- PyPI publication is out of scope here.
