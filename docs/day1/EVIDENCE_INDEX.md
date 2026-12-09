# Day 1 evidence index (2026-12-08)

Tracked evidence lives in `docs/day1/` (checksums in `docs/day1/SHA256SUMS`). Run bundles live in `./evidence/`
and are **git-ignored** by policy (they are local run artefacts); each one is anchored here by the SHA-256 of its
`SHA256SUMS` file, so a bundle presented later can be checked against this tracked record. Integrity only — not a
signature. Personal identifiers are redacted in every tracked file.

## Tracked records
| File | What it shows |
|---|---|
| `docs/day1/clean_install_demo_2026-12-08.txt` | First clean-wheel demo (2 experiments); superseded by r3, kept for history |
| `docs/day1/clean_install_demo_2026-12-08_r2.txt` | Demo after provenance/doctor changes (2 experiments); superseded by r3 |
| `docs/day1/clean_install_demo_2026-12-08_r3.txt` | **Final** demo: fresh venv, wheel only, run outside the repo; `doctor`, `list` (3 implemented), `inspect`, dry run, EXP-001/002/009 PASS, all bundles verified, two tampered copies rejected (exit 1), unsafe YAML / unknown ID / path-like ID rejected (exit 2) |
| `docs/day1/g1_verification_2026-12-08.txt` | `docs/history/development/DAY_01_EXECUTION_PLAN.md` G1 script run verbatim (editable install in a fresh venv; pytest 299 passed) |
| `docs/day1/rocky_vm_qualification_2026-12-08.txt` | Rocky 9 VM: failed first boot + diagnosis, fixed boot, guest checks, guest provisioning, clean shutdown |
| `docs/day1/python_compat_2026-12-08.txt` | Final qualification: lock + wheel on CPython 3.12.16, 3.13.18, 3.14.4 (fresh venvs, 291 non-Docker tests against the installed package, EXP-001/002/009 PASS, evidence verified) |
| `docs/day1/g1_verification_2026-12-08_final.txt` | G1 script re-run on the corrected candidate (D1-DEF-005/006 fixed): editable install, list, dry run, EXP-001 PASS, verify OK, one-byte tamper rejected (exit 1), pytest 303 passed |

## Local evidence bundles (git-ignored, `./evidence/`)
| Run ID | Experiment | Status | `verify-evidence` (re-run for this index) | SHA-256 of the bundle's `SHA256SUMS` | Source revision |
|---|---|---|---|---|---|
| `20261208T122618Z-65158834` | EXP-001 | PASS | OK | `345d6b8cfd2db18ad36fe0adf82cb82c5fa33ea7cdd7d8e6466efb72a3731bf4` | wheel install (commit `null`, reason recorded) |
| `20261208T122618Z-5545ce39` | EXP-002 | PASS | OK | `7ca5c12ca189470614401354b4691a7f0bcc166cce30ae30ac386c15e061c654` | wheel install (commit `null`, reason recorded) |
| `20261208T122619Z-9376010e` | EXP-009 | PASS | OK | `d34d2aed65c680b23081480755915bae162862b152b7835d782c2b15592b39d2` | wheel install (commit `null`, reason recorded) |
| `20261208T122701Z-6c86a538` | EXP-001 | PASS | OK | `74544a2b85a70ad6948c5b3a7e3353c0554634d497ee9600bc27b0b7bbd43ec2` | editable install, commit `22c0e15192d0…`, dirty (docs only) |
| `20261208T122240Z-d82cf8cb` | EXP-002 | PASS | OK | `7201909cdd320a930074b41d399b2a1afe14a7603818177194298c26814fb187` | source checkout, commit `e34302943515…`, dirty (docs only) |

Earlier bundles in `./evidence/` from the r1/r2 demos are also PASS and verify; they are superseded and not
referenced by the matrices. Test-suite bundles are written to pytest temporary directories and not kept.

## Not evidence
`report.html` is not produced in 1.0.0.dev1; every manifest lists it under `missing` with the reason (Day 5 scope).
Hosted CI has **not run** (push not approved). No benchmark, fault or recovery evidence exists yet.
