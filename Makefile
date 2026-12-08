# LinuxForge 1.0 developer targets. All tools run from the project virtual environment.
# Nothing here uses sudo, touches system configuration, or contacts a remote repository.
PY      ?= .venv/bin/python
SHELLCHECK ?= .venv/bin/shellcheck
SCRIPTS := docs/phase0/env_probe.sh docs/phase0/test_env_probe.sh docs/phase0/readiness_probe.sh scripts/day1_demo.sh scripts/vm_rocky_qualify.sh scripts/python_compat.sh

.PHONY: help venv install lint format typecheck test test-fast test-docker shellcheck matrices check build clean-install demo clean

help:  ## List targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

venv:  ## Create .venv (Python >= 3.12)
	python3 -m venv .venv

install: venv  ## Install pinned deps and the package (editable)
	.venv/bin/pip install -r requirements.lock
	.venv/bin/pip install -e . --no-deps

lint:  ## ruff lint + format check
	$(PY) -m ruff check src tests
	$(PY) -m ruff format --check src tests

format:  ## Apply ruff formatting
	$(PY) -m ruff format src tests

typecheck:  ## mypy --strict
	$(PY) -m mypy

test:  ## Full test suite with branch coverage (Docker tests skip with a reason if unavailable)
	$(PY) -m pytest --cov=linuxforge --cov-report=term

test-fast:  ## Tests without Docker
	$(PY) -m pytest -m "not docker"

test-docker:  ## Rootless Docker smoke + enforcement tests only
	$(PY) -m pytest -m docker -v

shellcheck:  ## ShellCheck the Phase 0 scripts and run the SELinux regression script
	$(SHELLCHECK) $(SCRIPTS)
	bash docs/phase0/test_env_probe.sh

matrices:  ## Verify generated matrices are up to date
	$(PY) docs/phase0/build_matrices.py --check

check: lint typecheck shellcheck matrices test  ## Every local quality gate
	git diff --check

build:  ## Build sdist + wheel into dist/
	$(PY) -m build

clean-install: build  ## Install the wheel into a fresh throwaway venv and smoke-test it
	rm -rf build/clean-venv
	python3 -m venv build/clean-venv
	build/clean-venv/bin/pip install -q dist/linuxforge-*.whl
	cd /tmp && $(CURDIR)/build/clean-venv/bin/linuxforge --version
	cd /tmp && $(CURDIR)/build/clean-venv/bin/linuxforge inspect EXP-001
	cd /tmp && $(CURDIR)/build/clean-venv/bin/linuxforge run EXP-002 --dry-run

demo:  ## Run EXP-001/002 and verify their evidence (writes ./evidence/)
	.venv/bin/linuxforge run EXP-001
	.venv/bin/linuxforge run EXP-002
	for d in evidence/2*/; do .venv/bin/linuxforge verify-evidence "$$d" || exit 1; done

clean:  ## Remove build outputs (never evidence or VM data)
	rm -rf build dist .pytest_cache .mypy_cache .ruff_cache .coverage
