# Development

LinuxForge 1.0 is feature-complete. This page is for fixing defects and maintaining the documentation; the rules for contributions are in [CONTRIBUTING.md](../CONTRIBUTING.md).

## Set up

```bash
git clone https://github.com/Aditya123130/LinuxForge.git
cd LinuxForge
make install
make help
```

`make install` creates `.venv` with the pinned runtime and development tools.

## Repository layout

| Path | Contents |
|---|---|
| `src/linuxforge/` | The package: `cli.py`, `core/`, `operations/`, `backends/`, `lab/`, `safety/`, `evidence/`, `benchmarking/` |
| `experiments/` | Experiment and fault definitions, and the suites |
| `laboratories/` | Compose file and image build sources |
| `scripts/` | Bash lab scripts, the matrix generator, release checks |
| `tests/` | Unit, integration, CLI, security, regression, Docker and browser tests |
| `docs/` | Documentation, tracked evidence, release records and history |

The [architecture](architecture.md) explains how the parts fit together.

## Tests

| Command | What it runs |
|---|---|
| `make check` | Every local check: lint, types, ShellCheck, generated files and the full test suite with coverage |
| `make ci` | The steps of the CI workflow, without Docker |
| `make test-fast` | All tests except Docker |
| `make test-docker` | Docker tests only |
| `make test-browser` | Reports in headless Chromium, including accessibility checks |

The browser tests need Chromium once: `.venv/bin/playwright install chromium`. Tests whose capability is missing are skipped with a reason, so read the skip count before you call a run complete.

## Generated and protected files

- The CSV files and generated tables in `docs/traceability/` come from `scripts/build_matrices.py`. Edit the script, then run it.
- `docs/evidence/` and `docs/history/` are records. Do not edit them, even to fix wording or paths.
- `tests/regression/test_docs_navigation.py` checks links and paths in the current documentation.

## Changing the reports

The templates and styles are Python strings in `src/linuxforge/evidence/` (`theme.py`, `layout.py`, `report.py`, `overview.py`). Follow the [design system](design-system.md), and run `make test-browser` and `.venv/bin/python scripts/frontend_contrast.py`.

## Packages

```bash
make build
make clean-install
```

`make clean-install` installs the wheel in a fresh environment outside the source tree and runs it. Tags and releases are made only by the project owner.
