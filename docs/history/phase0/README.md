# Phase 0 evidence and tools

Historical files are never overwritten; new probe runs are saved under dated names. `SHA256SUMS` covers every file
here, including the git-ignored raw probe (kept locally only).

| File | Kind | Notes |
|---|---|---|
| `env_probe.sh` | tool (read-only) | Environment probe, revision 2 (SELinux fix PH0-DEF-001, IP/MAC redaction). Sourceable for tests |
| `test_env_probe.sh` | regression test | 24 assertions over synthetic SELinux fixtures |
| `readiness_probe.sh` | tool (read-only) | Docker, systemd, KVM readiness, revision 2 |
| `build_matrices.py` | generator | Requirements and syllabus matrices (CSV + Markdown); `--check` validates |
| `environment_probe.txt` | evidence, 2026-12-06 | Revision 1 output, **unmodified**, contains the SELinux defect and unredacted network identifiers; git-ignored |
| `environment_probe_corrected.txt` | evidence, 2026-12-06 | Revision 2 output |
| `environment_probe_2026-12-08.txt` | evidence | Revision 2, after the owner's installs |
| `readiness_probe.txt` | evidence, 2026-12-06 | Revision 1 |
| `readiness_probe_2026-12-08.txt` | evidence | Revision 2 |
| `python_dependency_validation.txt` | evidence, 2026-12-06 | CPython 3.12/3.13/3.14 smoke tests, pip freeze |
| `test_env_probe_output.txt` | evidence, 2026-12-06 | Regression test output |
| `closure_verification_2026-12-08.txt` | evidence, 2026-12-08 | Phase 0 closure checks from the agent session (integrity, counts, rootless Docker, KVM, `/dev/kvm` investigation) |
| `pdf_checksums.sha256` | integrity | Governing PDFs (verify: `sha256sum -c docs/phase0/pdf_checksums.sha256` from repo root) |

Verify this directory: `cd docs/phase0 && sha256sum -c SHA256SUMS`.
