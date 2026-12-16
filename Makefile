# LinuxForge 1.0 developer targets. All tools run from the project virtual environment.
# Nothing here uses sudo, touches system configuration, or contacts a remote repository.
PY      ?= .venv/bin/python
SHELLCHECK ?= .venv/bin/shellcheck
SCRIPTS := docs/history/phase0/env_probe.sh docs/history/phase0/test_env_probe.sh docs/history/phase0/readiness_probe.sh scripts/day1_demo.sh scripts/vm_rocky_qualify.sh scripts/python_compat.sh scripts/g1_verify.sh scripts/g2_verify.sh scripts/g3_verify.sh scripts/g4_verify.sh scripts/g5_verify.sh scripts/g6_verify.sh scripts/g7_verify.sh scripts/demo.sh scripts/quickstart_check.sh scripts/review_archive.sh $(wildcard scripts/bash_lab/*.sh)
LAB_IMAGE ?= linuxforge/lab-base:1.0

.PHONY: test-browser help venv install lint format typecheck test test-fast test-docker shellcheck matrices check ci build clean-install demo clean lab-image lab-images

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

test-browser:  ## Headless-browser checks of the rendered pages (skip if Playwright/Chromium is unavailable)
	$(PY) -m pytest -m browser -v

test-docker:  ## Rootless Docker smoke + enforcement tests only
	$(PY) -m pytest -m docker -v

shellcheck:  ## ShellCheck all project scripts (incl. Bash lab), bash -n, and the SELinux regression script
	$(SHELLCHECK) $(SCRIPTS)
	for s in $(SCRIPTS); do bash -n "$$s" || exit 1; done
	bash docs/history/phase0/test_env_probe.sh

matrices:  ## Verify generated matrices are up to date
	$(PY) scripts/build_matrices.py --check

check: lint typecheck shellcheck matrices test  ## Every local quality gate
	git diff --check

lab-image:  ## Build the lab container image in the ROOTLESS daemon (pinned Alpine digest; labelled)
	docker --context rootless build --pull=false -t $(LAB_IMAGE) laboratories/docker/lab-base
	docker --context rootless image inspect --format '{{.Id}} {{index .Config.Labels "io.linuxforge.owned"}}' $(LAB_IMAGE)

LAB_SERVICES := db dns web ssh client
lab-images:  ## Build the five default-lab images in the ROOTLESS daemon (pinned digest + apk versions; no pull)
	for s in $(LAB_SERVICES); do \
		docker --context rootless build --pull=false -t linuxforge/lab-$$s:1.0 laboratories/docker/lab-$$s || exit 1; \
	done
	for s in $(LAB_SERVICES); do \
		docker --context rootless image inspect --format "{{.Id}} {{index .Config.Labels \"io.linuxforge.owned\"}} lab-$$s" linuxforge/lab-$$s:1.0 || exit 1; \
	done

build:  ## Build sdist + wheel into dist/
	$(PY) -m build

ci:  ## The steps of .github/workflows/ci.yml, run locally (no Docker, no VM: as on a hosted runner)
	$(MAKE) lint typecheck shellcheck matrices
	LINUXFORGE_SKIP_DOCKER=1 $(PY) -m pytest -m "not docker and not vm" --cov=linuxforge --cov-report=term
	$(MAKE) clean-install
	git diff --check 4b825dc642cb6eb9a060e54bf8d69288fbee4904 HEAD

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

clean:  ## Remove build outputs and dist/ (never evidence or VM data)
	rm -rf build dist .pytest_cache .mypy_cache .ruff_cache .coverage
