# Security test evidence: what exists and how to reproduce it

Everything below was run **internally by the engineering agent** (Claude Code). It is evidence for the reviewer to re-run and challenge. It is not an independent result. Control IDs (SC-nn) refer to `SECURITY_CONTROLS_MATRIX.csv`.

## 1. Automated suites (Python only, safe anywhere)

```bash
.venv/bin/python -m pytest -q -p no:cacheprovider -m security
```
- What it is: 448 tests carry the `security` marker (at 1.0.0); `tests/security/` alone holds 377.
- Python only: yes, except the few tests that carry the docker marker.

```bash
.venv/bin/python -m pytest -q -p no:cacheprovider -m "not docker and not vm"
```
- What it is: the full suite without Docker (1,114 tests on `086ce87`, all passed; the full suite on the final source `a4366b7` is 1,196, see `docs/release/qualification/FINAL_TEST_SUMMARY.md`).

```bash
.venv/bin/python -m pytest -q -p no:cacheprovider tests/regression
```
- What it is: regression tests for defects closed in the final campaign (FIN-DEF-001 and FIN-DEF-002).

The final run counts for the reviewed revision are in `docs/release/final/g7_verification_1.0.0_*.txt` and `docs/release/qualification/FINAL_TEST_SUMMARY.md`.

## 2. Docker isolation (environment-specific: rootless Docker)

```bash
make test-docker
```
- Covers: memory, pids and CPU limits; read-only root filesystem; `network none`; lab up/down twice; TLS 1.1 refused; generic cleanup never touching the Compose lab.

```bash
.venv/bin/linuxforge run EXP-054
```
- Covers: cgroup limit enforcement, recorded as evidence.

If you are not using rootless Docker, LinuxForge must refuse to run. To check this, point the `rootless` context elsewhere in a throwaway Docker configuration:
- Expected result: `SafetyViolation` and no container created.
- Unit test: `tests/unit/test_docker_backend_paths.py::test_verify_rootless_refusals`.

## 3. LAMP negative tests (environment-specific: the lab; bounded and local)

```bash
.venv/bin/linuxforge lab up
.venv/bin/linuxforge run EXP-035
```
- Covers: assertions `https_verified`, `injection_rejected`, `injection_no_rows`.

Manual probes against the lab's registry endpoint:
- Use the lab CA from `~/.local/state/linuxforge/lab/ca.crt`.
- Add `--resolve web.lab.linuxforge.test:18001:127.0.0.1` to each command.

| # | Probe | Expected | Observed internally, 2026-12-09, on `086ce87` | Re-run on `a4366b7` (after LF-REV-001..004) |
|---|---|---|---|---|
| 1 | `GET /registry.php` | 200 JSON list | 200 | 200 |
| 2 | `GET ?runs=EXP-001' OR '1'='1` | 400 invalid experiment id | 400 | 400 |
| 3 | `GET ?category=x' UNION SELECT 1--` | 400 | 400 | 400 |
| 4 | `GET ?category=<script>alert(1)</script>` | 400, nothing reflected | 400 `{"error":"invalid category"}` | 400 `{"error":"invalid category"}` |
| 5 | `PUT` and `DELETE` | 405 | 405, 405 | 405, 405 |
| 6 | `POST action=drop` | 400 unknown action | 400 | 400 |
| 7 | `POST run_id=lf-x'; DROP TABLE runs;--` | 400 invalid run id | 400 | 400 |
| 8 | `POST status=<b>PASS</b>` | 400 | 400 invalid registration | 400 (sent without other fields: `invalid run id`) |
| 9 | `GET /db.inc` | 403 (never served) | 403 | 403 |
| 10 | `GET /.htaccess` | 403 or 404 | 404 | 404 |
| 11 | `curl --tlsv1.1 --tls-max 1.1` | Handshake failure | curl exit 35 | curl exit 35 |
| 12 | Runs for EXP-001 after probes 6-8 | Unchanged | `{"runs":[],"count":0}` | `{"runs":[],"count":0}` |

Afterwards:

```bash
.venv/bin/linuxforge lab down
```
- Expected: `verified clean: True`.

Re-run on `a4366b7`: EXP-034 and EXP-035 PASS, and both bundles verify. `verified clean: True`; 0 owned containers and networks left. The certificate verified for `web.lab.linuxforge.test` through the lab CA. Its full SAN list was not re-inspected.

Observed internally on `086ce87`:
- `verified clean: True`;
- 0 owned containers left;
- certificate names `web.lab.linuxforge.test`, `www.lab.linuxforge.test`, `localhost` and `IP:127.0.0.1` (the IP name is intentional; see `lab/pki.py`).

## 4. Secrets (safe anywhere)

```bash
git grep -n -I -E 'BEGIN (RSA |OPENSSH |EC |)PRIVATE KEY|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30}' -- .
```
- Expected: no output. Observed internally: no output.

```bash
git grep -n -I -i 'passw' -- laboratories src/linuxforge/lab
```
- Expected: only code that reads a generated password file, plus `PasswordAuthentication no`.

## 5. Evidence integrity and rendering (safe anywhere)

```bash
.venv/bin/python -m pytest -q tests/security/test_evidence_tamper.py tests/security/test_evidence_verify_paths.py tests/security/test_report_escaping.py tests/security/test_overview_page.py
```

Manual tamper check:

```bash
cp -r docs/evidence/runs/<bundle> /tmp/b
sed -i s/PASS/FAIL/ /tmp/b/result.json
.venv/bin/linuxforge verify-evidence /tmp/b
```
- Expected: exit 1, with the changed file named.

Browser checks:

```bash
make test-browser
```
- What it runs: Chromium only (Playwright), at 4 viewports, with axe-core.
- Limit: automated accessibility checks do **not** prove WCAG conformance. No screen reader was used.

## 6. Fault and recovery correctness (safe anywhere for the engine; FLT-01 and FLT-10 need the lab)

```bash
.venv/bin/python -m pytest -q tests/integration/test_recovery_engine.py
```
- Covers: a failed recovery, an unconfirmed fault, an undetected fault, a cleanup failure, an interrupt and a verify-step error, all of which must never be PASS.

```bash
.venv/bin/linuxforge fault --list
```

## 7. Earlier internal adversarial testing

`docs/history/development/SECURITY_ADVERSARIAL_TEST_REPORT.md` holds 292 lines of attack cases and outcomes from the Days 1-5 hardening audit (internal).
