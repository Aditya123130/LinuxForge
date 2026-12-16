# Cleanup decisions

| Classification | Decision and reason |
|---|---|
| KEEP | Application modules, catalogue, Bash lab scripts, container build sources, tests, configuration, licence and original evidence remain. No runtime Python modules moved. |
| ARCHIVE | Continue PR #1's 13 day-document moves; additionally move ten planning/readiness/audit records to `docs/history/development/`, byte-for-byte. Archive the superseded release-gate assessment. |
| PRIVATE | Remove academic report draft, academic presentation and personal submission instructions from this proposed HEAD. Preserve originals in the owner's local work area. A19/A20 remain incomplete and outside software scope. |
| REGENERATE | Update generator evidence paths and regenerate requirements and syllabus matrices; update current navigation and reviewer identity pointers. |
| DELIBERATELY RETAIN | Root acceptance matrices, release identities and review forms are referenced by gate/handover scripts. Keep them discoverable through the technical index rather than mass-moving integrity-sensitive records. |
| REMOVE | No original evidence or application assets removed. No removal based on filename alone. Three academic-only files are removed for the explicit owner scope decision above. |

A pre-change reference inventory records generator, script, traceability and handover dependencies. The only changed release-helper behavior is A19: it reports CONDITION without reading a private report. Two tests cover an absent report and an unrelated private report. Historical transcripts and manifests retain original paths and hashes. The archive index maps the relocated files; historical bare paths are not current navigation.
