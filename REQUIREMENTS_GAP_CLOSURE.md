# LinuxForge 1.0: requirements gap closure (Days 1-5 retrospective)

Date: 2026-12-09. Branch: `hardening/days1-5`.

Status words follow `CLAUDE.md`:
- VERIFIED means executed, with evidence.
- DEMONSTRATED and DOCUMENTED never count as verified.
- BLOCKED needs owner authorization.

Matrix statuses are produced by `docs/phase0/build_matrices.py` (the 'Days 1-5 retrospective hardening' layer); the CSVs are never edited by hand.

Result: 238 of 409 requirements VERIFIED before the TST-05 change, 239 after it (230 at G5).

## 1. Gaps closed by this campaign

| Requirement | Priority | Before | After | What was done | Evidence |
|---|---|---|---|---|---|
| CORE-004 Package discovery | MIN | NOT_STARTED | VERIFIED | `doctor` reports the package manager, the native programs and the allowlisted programs, without running them (`core/capabilities.py`, `2cfc551`) | `tests/unit/test_capabilities_catalogue.py`; `doctor` in `docs/hardening/g1_requalification_2026-12-09.txt` |
| SEC-017 SSH keys | MIN | NOT_STARTED | VERIFIED | EXP-033: key-only login plus a negative control. An ephemeral unauthorized ed25519 key is refused, with no command output (`2cfc551`) | EXP-033 PASS `20261209T005826Z-6eddc09b` (`docs/hardening/g3_requalification_2026-12-09.txt`) |
| NET-001 Interface inspection | MIN | IN_PROGRESS | VERIFIED | `inspect_network_interfaces` (host, read-only; addresses counted, never recorded) in EXP-019, alongside the lab inspection (EXP-028) | EXP-019 PASS `20261209T005205Z-1cad8885` (`docs/hardening/g2_requalification_2026-12-09.txt`) |
| NET-002 IPv4/IPv6 addressing | MIN | IN_PROGRESS | VERIFIED | IPv4 local and loopback, and IPv6 addresses by scope, counted in EXP-019; lab IPv4 in EXP-028 | same |
| NET-007 Host names | MIN | IN_PROGRESS | VERIFIED | `inspect_hostname` (set, RFC 1123 valid, consistent with `/etc/hostname` and `/etc/hosts`; the name itself never recorded) in EXP-019; lab name resolution in EXP-029. Changing the host name is out of scope (host setting) | EXP-019 `20261209T005205Z-1cad8885` (G2 record) and EXP-029 `20261209T005824Z-5952b7ac` (G3 record) |
| SAFE-09 Redact; escape HTML; verify manifests | MIN | IN_PROGRESS | VERIFIED | HTML escaping and CSP (Day 5), plus host IPv6 redaction (HRD-012), strict manifest JSON (HRD-008..011) and inert terminal output (HRD-025) | `tests/security/test_report_escaping.py`, `test_evidence_tamper.py`, `test_evidence_verify_paths.py`, `tests/cli/test_cli.py::test_hrd_025_*` |
| SAFE-12 Stop if ownership or isolation is unproven | MIN | IMPLEMENTED | VERIFIED | Tested refusals: missing capability → BLOCKED before execution; unverified cleanup forces FAIL; unproven stale-workspace ownership is left in place (HRD-004); containers without both labels are never removed | `integration/test_lifecycle.py`, `unit/test_workspace_guards.py::test_h_def_*`, `unit/test_docker_backend_paths.py::test_cleanup_refuses_containers_without_both_labels` |
| TST-05 Regression tests | MIN | IN_PROGRESS | VERIFIED | Every regression test named in `DEFECT_CLOSURE_MATRIX.csv` now carries the `regression` marker: 112 cases (stretch 15) | `pytest -m regression`: 112 passed |

## 2. Gaps that remain, with reasons

| Requirement(s) | Status | Reason |
|---|---|---|
| SEC-004 su/sudo | IN_PROGRESS | su between lab accounts is verified. su to root needs an interactive TTY password prompt. sudo is not configured in the lab, and it is never automated on the host (hard rule). Carried as a stated limitation (`LIMITATIONS.md`). |
| SVC-11, SAFE-06 legacy-service exposure | IN_PROGRESS / NOT_STARTED | No legacy protocol service exists (EXP-037..042 not implemented), so there is nothing to confine. Recorded in the freeze as out of scope. |
| SVC-04 DNS/DHCP; NET-010 routing | IN_PROGRESS | DNS and route inspection are verified. DHCP and route changes are class C (disposable VM). |
| FS-012..019, EXP-021..026 storage | BLOCKED | Destructive storage, even on VM disks, needs owner authorization (unchanged). |
| SEC-006..016, SEC-020, SAFE-16, EXP-049..052 SELinux/firewalld/audit | NOT_STARTED | Class C: disposable Rocky VM sessions. Not attempted in this campaign. |
| NET-003..005, 011, 012, 015; EXP-027, 030..032, 036, 055..057 | NOT_STARTED | Class C (VM networking, NFS, namespaces with privileges, VM isolation, Kubernetes). |
| EXP-037..042, SVC-05..08, NET-016..018, FLT-03/04/05/08/09, BENCH-07 | NOT_STARTED | Optional class B items (TGT/STR). They are excluded from the 1.0 freeze and listed as limitations. |
| TST-08, TST-11..14, PKG-01 | Day 6 | Test-count reporting, CI records, final layout review. |
| A18 independent review | OUTSTANDING | See `POST_AUDIT_GATES.md` §5. Not satisfied by internal review. |

## 3. Test counts (collected 2026-12-09)

1102 tests are collected. Markers overlap, so a test can be counted under several markers.

| Marker | Count |
|---|---|
| unit | 414 |
| integration | 255 |
| security | 438 |
| regression | 112 (9 before the markers were added) |
| cli | 49 |
| recovery | 31 |
| docker | 37 |
| vm | 0 |
