# Security architecture (reference)

This file is a short map. It does not repeat the existing documents:

| Document | What it gives you |
|---|---|
| `docs/architecture.md` §0 ("as built") | The layers and packages as implemented: interface `cli.py`; orchestration `core/`; engines (executor, lifecycle, recovery, evidence); adapters `operations/`; backends (`backends/`, `lab/`); safety `safety/` |
| `SECURITY.md` | Each boundary, its mechanism, and the test that covers it |
| `docs/safety-boundaries.md` | The operating rules (no root, no sudo, environment classes A/B/C, rootless Docker only, no destructive storage outside the VM) |
| `THREAT_MODEL.md` (this directory) | Assets, actors, trust boundaries, and threats T1-T16 |
| `SECURITY_CONTROLS_MATRIX.csv` (this directory) | Each control mapped to its source files, tests and a reproduction command |

## The four places where untrusted input enters

1. **`core/yamlsafe.py` → `core/schema.py` → `core/catalogue.py`.** A definition becomes typed models, or is rejected. Only registered operation names resolve (`core/registry.py`). Each operation has a Pydantic parameter model in `operations/*.py`.
2. **`core/executor.py`.** This is the only place a subprocess starts. It takes an argv list of an allowlisted program, with a fixed `PATH`, a minimal environment, stdin closed, a new session and process group, a timeout and bounded output.
3. **`evidence/verify.py`.** This is the only path by which bundle bytes are read for display or indexing. Callers use `verify_bundle(...).contents`, the verified bytes, never a second read.
4. **`laboratories/docker/lab-web/app/registry.php`.** The lab application's HTTP input.

## Where effects leave LinuxForge

| Effect | Mechanism |
|---|---|
| Host filesystem writes | Only `core/workspace.py`, under the user's state directory |
| Docker | Only `backends/docker.py` and `lab/environment.py`, both on the `rootless` context, with an endpoint check |
| Network | Lab ports on 127.0.0.1 |
| Files the user asked for | `linuxforge report -o FILE` and `coverage --html FILE`. Both refuse to overwrite and refuse to write into a bundle |
