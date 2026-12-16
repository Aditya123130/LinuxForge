# LinuxForge 1.0.0: current release gate status

**The source is public on `main`. There is no `v1.0.0` tag or GitHub release.**

| Item | Status |
|---|---|
| A11, independent human security review | CONDITION: outstanding |
| A18, independent human code review | CONDITION: outstanding |
| A19 and A20, academic deliverables | Managed by the owner outside the software ([scope](../ACADEMIC_SCOPE.md)); not claimed complete |
| All other acceptance items | PASS at `c0f1e99` (G7 r4, 2026-12-09) |

AI execution, AI review and self-review do not close A11 or A18.

The G7 result and the human review archive (`46e7808`, see [FINAL_RELEASE_ARTIFACTS.md](FINAL_RELEASE_ARTIFACTS.md)) belong to those exact revisions. Later changes to documentation and reports have been tested but have not had a new G7 run. Before a release, the owner should choose the final commit, run G7 on it and build a new review archive.

Tagging and releasing need the owner's explicit approval. An [earlier assessment](../../history/development/FINAL_RELEASE_GATE_STATUS_pre_maintenance.md) is kept in the history.
