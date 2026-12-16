#!/usr/bin/env bash
# LinuxForge 1.0 - Python compatibility qualification (requirement PKG-04, risk R-28).
#
# For each interpreter given on the command line:
#   1. create an isolated venv under OUT_DIR,
#   2. install the pinned set from requirements.lock,
#   3. install the built wheel (dist/linuxforge-*.whl) without dependencies,
#   4. check the console entry point, run the non-Docker test suite against the installed package,
#   5. run EXP-001, EXP-002 and EXP-009 from outside the checkout and verify their evidence.
# Nothing outside OUT_DIR is written. Usage:
#   scripts/python_compat.sh OUT_DIR /path/to/python3.12 /path/to/python3.13 ...
set -euo pipefail

if [[ $# -lt 2 ]]; then
    echo "usage: $0 OUT_DIR PYTHON..." >&2
    exit 2
fi
out=$1
shift
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
shopt -s nullglob
wheels=("$repo"/dist/linuxforge-*.whl)
if [[ ${#wheels[@]} -ne 1 ]]; then
    echo "expected exactly one wheel in dist/ (run 'make build' after 'make clean')" >&2
    exit 2
fi
wheel=${wheels[0]}
mkdir -p "$out"
overall=0

for py in "$@"; do
    ver=$("$py" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')
    venv="$out/venv-$ver"
    work="$out/run-$ver"
    echo "=== CPython $ver ($py)"
    rm -rf "$venv" "$work"
    "$py" -m venv "$venv"
    "$venv/bin/pip" install -q --disable-pip-version-check -r "$repo/requirements.lock"
    "$venv/bin/pip" install -q --disable-pip-version-check --no-deps "$wheel"
    "$venv/bin/pip" check
    "$venv/bin/linuxforge" --version
    "$venv/bin/linuxforge" --help >/dev/null && echo "--help: exit 0"
    # Tests import the installed package: run from a copy of tests/ outside the source tree.
    mkdir -p "$work"
    cp -r "$repo/tests" "$work/tests"
    cp "$repo/pyproject.toml" "$work/pyproject.toml"
    mkdir -p "$work/docs/history/phase0"
    cp "$repo/docs/history/phase0/env_probe.sh" "$work/docs/history/phase0/"
    # Static lab files read by the Compose security tests (tests/security/test_lab_compose.py); D6-DEF-002.
    cp -r "$repo/laboratories" "$work/laboratories"
    # The ShellCheck cases look for .venv/bin/shellcheck next to tests/; without it they skip.
    if [[ -x "$repo/.venv/bin/shellcheck" ]]; then
        mkdir -p "$work/.venv/bin" && ln -s "$repo/.venv/bin/shellcheck" "$work/.venv/bin/shellcheck"
    fi
    status=0
    (cd "$work" && LINUXFORGE_SKIP_DOCKER=1 "$venv/bin/python" -m pytest -q -p no:cacheprovider -m "not docker" \
        2>&1 | tail -3) || status=1
    # The installed package must come from the venv, not from the checkout.
    "$venv/bin/python" -c 'import linuxforge, sys; p = linuxforge.__file__; print("package:", p); sys.exit("src" in p.split("/"))'
    ev="$work/evidence"
    for exp in EXP-001 EXP-002 EXP-009; do
        rc=0
        (cd "$work" && "$venv/bin/linuxforge" run "$exp" --evidence-dir "$ev" >"$work/$exp.out" 2>&1) || rc=$?
        echo "$exp: exit $rc ($(grep -oE "^EXP-[0-9]+ .*: [A-Z]+$" "$work/$exp.out" | head -1 || true))"
        [[ $rc -eq 0 ]] || status=1
    done
    for b in "$ev"/2*/; do
        "$venv/bin/linuxforge" verify-evidence "$b" >/dev/null && echo "verify-evidence $(basename "$b"): OK" || status=1
    done
    echo "=== CPython $ver result: $([[ $status -eq 0 ]] && echo PASS || echo FAIL)"
    [[ $status -eq 0 ]] || overall=1
done
exit "$overall"
