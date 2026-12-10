# PR #1 integration validation

> **Packaging erratum:** the published `4a92966` sdist differs from the recorded `b783133` sdist because an unanchored README pattern included this report. The previous packaged-input equivalence claim is superseded. See [the confirmed cause and correction](SDIST_SCOPE_ERRATUM.md). Historical results and source-bound hashes below are retained.

## Scope and sequence

Continue the existing draft cleanup PR #1 without rewriting commits. Verified ancestry: published main `42ee58f` → existing PR head `e348bba` → professionalization `370ca95` → execution records `bd332f7`. The active local branch is `docs/professionalize-validation`; its eventual approved update targets the existing remote `docs/clean-public-repository-structure` branch.

The owner deferred Wiki publication and nonessential Wiki navigation to the 2.0 documentation phase on 2026-12-10. Prepared Wiki artifacts remain local for that phase. They are not part of this PR and their availability is not a merge condition. The README and technical index describe the existing 1.0 CLI, rootless laboratory and offline reports.

Application source, experiment/lab assets, dependency/build configuration, original qualification evidence and security boundaries remain unchanged. The earlier A19 owner-scope helper correction and its two tests remain part of the professionalization commits. A11/A18 human reviews remain pending; no official release is authorized.

## Prior evidence and current checks

[Earlier maintenance validation](../maintenance/README.md) records the source/package candidate `370ca95` and its historical hashes. Its Wiki-before-merge recommendation is superseded by the owner's sequence above. Those earlier records and hashes remain unchanged and must not be applied to rebuilt packages.

Fresh validation was executed on Ubuntu 26.04.1 / WSL2, x86_64. The build/A16 source is `b7831332acb0e848879567f4da9fdbfc68dbbb01`, tree `d667be4a470182d790c6b70d83c057bb0a2cfb22`. The subsequent record commit changes this nested README, which the original sdist pattern included; its sdist therefore differs. The earlier claim of identical packaged inputs was incorrect (see the erratum).

| Check | Actual result |
|---|---|
| `make check` | Exit 0; 1198 passed, 0 failed, 0 skipped; 233.96 s |
| `make ci` | Exit 0; 1161 passed, 37 Docker tests deselected; 101.63 s |
| Line coverage | 5955/6214 = 95.83% |
| Branch coverage | 1612/1780 = 90.56% |
| Static/shell/generated checks | Ruff, format, strict mypy, ShellCheck, Bash syntax, 24 probe checks, matrices and whitespace passed |
| Full-suite capabilities | 37 Docker and 26 Chromium tests executed; one intentional TLS 1.1 negative-probe deprecation warning |
| Current Markdown navigation | 129 links in 89 files; 0 missing targets, 0 unresolved anchors; no Wiki URLs |
| Clean wheel installs outside checkout | Python 3.12.16, 3.13.18, 3.14.4; version/help, doctor, list, packaged definitions, EXP-001, Bash EXP-043 and evidence verification passed |
| Clean sdist install | Python 3.14.4; dependency check, representative CLI runs and evidence verification passed |
| A16 | Clean local clone of the committed source, fresh venv, every README command exit 0; Docker/LAMP day3 and FLT-01 passed; teardown verified clean |
| Reproducibility and source correspondence | Two wheel/sdist builds byte-identical with SOURCE_DATE_EPOCH=1700000000; runtime modules and package assets match source bytes |

[PACKAGE_IDENTITY.json](PACKAGE_IDENTITY.json), [SHA256SUMS](SHA256SUMS), [A16.json](A16.json), [VALIDATION.json](VALIDATION.json), [LINK_AUDIT.json](LINK_AUDIT.json) and [SOURCE_ARCHIVE.json](SOURCE_ARCHIVE.json) identify the actual checks and artifacts. The new archive is separately named and all 527 files match its source commit. Prior package and archive identities are preserved as historical evidence.

The first clean-install attempts failed because the 4.9 GB `/tmp` tmpfs was full. Only obsolete task-created virtual environments were removed; logs, source and artifacts were retained. Fresh retries used `/var/tmp` on the Linux filesystem and passed. These installation failures were environmental and were not hidden as passes. [VALIDATION.json](VALIDATION.json) distinguishes them from the successful reruns. No runtime code or tests were weakened.

Git comparison confirmed unchanged application source, catalogue, lab assets, dependencies, build metadata and Makefile. The workflow edit is a comment; its parsed configuration is unchanged. 169 original evidence files matched their published bytes. The existing PR's one evidence-index path correction remains intact; it changes navigation, not the underlying transcript.

A16 validates a clean local clone of this unpushed source. It does not claim that this candidate is already available from GitHub. Docker image builds used the existing cache. Developer gates and image build contexts require the source checkout; standalone distributions are validated for runtime installation. VM/hardware execution and new independent human reviews were not performed.

At this original local-validation checkpoint, hosted CI was **NOT EXECUTED**. Fresh hosted CI has since passed for published `4a92966`, but the packaging erratum remains a merge blocker. Earlier PR run 48371251972 passed for `e348bba`; it is not a pass for the new head. The workflow is active. GitHub reports main unprotected with no required-check contexts or rulesets, so the owner workflow explicitly requires successful `test (3.12)`, `test (3.13)` and `test (3.14)` jobs for the exact final PR head before merge. Any changed head/base or failing required check must be reviewed before proceeding.

## Authorization boundary

Prepare and verify locally, then request approval for the exact candidate commit. After approval, update the existing PR branch without force and verify fresh Python 3.12/3.13/3.14 Actions jobs against that head. Request separate merge authorization only after all required checks pass and the reviewed diff is unchanged. After the authorized merge, synchronize main, record its exact merge commit, then start `feat/linuxforge-2.0` and read the 2.0 master plan. No 2.0 implementation begins before that merge.

## Readiness

**SUPERSEDED BY PACKAGING ERRATUM:** the historical local tests passed, but the declared record-only sdist equivalence was wrong. Published `4a92966` has green CI and remains NO-GO for merging until a corrected package/record candidate is reviewed, explicitly approved for publication, and freshly checked. Wiki access is not a blocker for this 1.0 cleanup. A11/A18 remain human-review release obligations; no official tag or release is authorized.
