# PR #1 integration validation

## Scope and sequence

Continue the existing draft cleanup PR #1 without rewriting commits. Verified ancestry: published main `42ee58f` → existing PR head `e348bba` → professionalization `370ca95` → execution records `bd332f7`. The active local branch is `docs/professionalize-validation`; its eventual approved update targets the existing remote `docs/clean-public-repository-structure` branch.

The owner deferred Wiki publication and nonessential Wiki navigation to the 2.0 documentation phase on 2026-12-10. Prepared Wiki artifacts remain local for that phase. They are not part of this PR and their availability is not a merge condition. The README and technical index describe the existing 1.0 CLI, rootless laboratory and offline reports.

Application source, experiment/lab assets, dependency/build configuration, original qualification evidence and security boundaries remain unchanged. The earlier A19 owner-scope helper correction and its two tests remain part of the professionalization commits. A11/A18 human reviews remain pending; no official release is authorized.

## Prior evidence and current checks

[Earlier maintenance validation](../maintenance/README.md) records the source/package candidate `370ca95` and its historical hashes. Its Wiki-before-merge recommendation is superseded by the owner's sequence above. Those earlier records and hashes remain unchanged and must not be applied to rebuilt packages.

Fresh local checks, README/A16 validation and reproducible package identities for the Wiki-free candidate are recorded here after execution. Hosted CI for the final candidate must run after an explicitly approved push. The existing PR's earlier CI result is not a pass for this candidate.

## Authorization boundary

Prepare and verify locally, then request approval for the exact candidate commit. After approval, update the existing PR branch without force and verify fresh Python 3.12/3.13/3.14 Actions jobs against that head. Request separate merge authorization only after all required checks pass and the reviewed diff is unchanged. After the authorized merge, synchronize main, record its exact merge commit, then start `feat/linuxforge-2.0` and read the 2.0 master plan. No 2.0 implementation begins before that merge.
