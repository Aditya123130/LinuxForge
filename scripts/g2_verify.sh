#!/usr/bin/env bash
# LinuxForge G2 gate verification (Day 2). Re-runs every G2 check from scratch and prints a redacted
# record with exit codes:
#
#   bash scripts/g2_verify.sh > docs/history/day2/g2_verification_<date>.txt
#
#  1. make check (ruff, mypy --strict, ShellCheck + bash -n, matrices --check, full pytest);
#  2. Bash lab script count and per-script ShellCheck/bash -n results;
#  3. the storage-guard tests (physical-device targets rejected);
#  4. `linuxforge run --suite day2` (class A natively, class B in the rootless lab container), then
#     verify-evidence for every bundle of that suite run and a `history` query for it;
#  5. no LinuxForge-owned container left in the rootless daemon;
#  6. the built wheel in a throwaway venv runs a packaged Bash lab experiment from outside the repo.
# Evidence goes to ./evidence/ (git-ignored). No sudo, no host network/account/storage changes.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO" || exit 3
PY=.venv/bin/python
LF=.venv/bin/linuxforge
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
FAIL=0

redact() { sed -e "s#$HOME#<home>#g" -e "s#$T#<tmp>#g" -e "s#\b$(id -un)\b#<user>#g" -e "s#$(hostname)#<host>#gi"; }
check() { # check NAME RC
    if [[ "$2" -eq 0 ]]; then echo "CHECK $1: PASS"; else echo "CHECK $1: FAIL (exit $2)"; FAIL=1; fi
}

echo "LinuxForge G2 verification - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "branch: $(git rev-parse --abbrev-ref HEAD)  commit: $(git rev-parse --short HEAD)  dirty: $([[ -n $(git status --porcelain -- . ':!docs/history/day2/g2_verification_*') ]] && echo yes || echo no)"
echo "python: $($PY --version)  linuxforge: $($LF --version)"

echo; echo "== 1. make check"
make check > "$T/check.log" 2>&1; rc=$?
grep -E '^(All checks passed|Success:|[0-9]+ passed, [0-9]+ failed|TOTAL|=+ .* (passed|failed).* =+$)' "$T/check.log" | redact
check make_check "$rc"

echo; echo "== 2. Bash lab scripts (bash -n + ShellCheck)"
n=0; bad=0
for s in scripts/bash_lab/*.sh; do
    n=$((n + 1))
    if bash -n "$s" && .venv/bin/shellcheck "$s"; then :; else bad=$((bad + 1)); echo "  problem: $s"; fi
done
scr=$(grep -l '^# SCR-[0-9][0-9]' scripts/bash_lab/*.sh | wc -l)
echo "scripts=$n  SCR-numbered=$scr  syntax/ShellCheck problems=$bad"
if [[ $bad -eq 0 && $scr -ge 15 ]]; then check scripts_ge_15_clean 0; else check scripts_ge_15_clean 1; fi
$PY -m pytest -q -p no:cacheprovider tests/integration/test_bash_lab_scripts.py 2>&1 | tail -1 | redact
check script_tests "${PIPESTATUS[0]}"

echo; echo "== 3. storage guard (physical-device targets rejected)"
$PY -m pytest -q -p no:cacheprovider tests/security/test_storage_guard.py 2>&1 | tail -1
check storage_guard "${PIPESTATUS[0]}"

echo; echo "== 4. suite run and evidence"
$LF run --suite day2 --json > "$T/suite.json" 2> "$T/suite.err"; rc=$?
echo "linuxforge run --suite day2: exit $rc"
check suite_day2 "$rc"
suite_id=$($PY - "$T/suite.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
print(d.get("suite_run_id", ""))
EOF
)
echo "suite_run_id=$suite_id"
$LF history --suite-run "$suite_id" --limit 100 --json > "$T/hist.json"; rc=$?
check history_query "$rc"
$PY - "$T/hist.json" <<'EOF' | redact
import collections, json, sys
rows = json.load(open(sys.argv[1]))
rows = rows if isinstance(rows, list) else rows.get("runs", [])
print(f"history rows={len(rows)} statuses={dict(collections.Counter(r['status'] for r in rows))}")
for r in sorted(rows, key=lambda r: r["experiment_id"]):
    print(f"  {r['experiment_id']} {r['status']:5} {r['backend']:6} run={r['run_id']} cleanup_verified={r['cleanup_verified']}")
EOF
ok=0; bad=0
for run_id in $($PY -c "import json,sys; d=json.load(open(sys.argv[1])); d=d if isinstance(d,list) else d.get('runs',[]); print(' '.join(r['run_id'] for r in d))" "$T/hist.json"); do
    if $LF verify-evidence "evidence/$run_id" > /dev/null 2>&1; then ok=$((ok + 1)); else bad=$((bad + 1)); echo "  verify failed: $run_id"; fi
done
echo "evidence bundles verified=$ok failed=$bad"
if [[ $bad -eq 0 && $ok -ge 26 ]]; then check evidence_verified 0; else check evidence_verified 1; fi

echo; echo "== 5. container residue"
left=$(docker --context rootless ps -a --filter label=io.linuxforge.owned=true -q | wc -l)
echo "owned containers remaining: $left"
if [[ "$left" -eq 0 ]]; then check no_container_residue 0; else check no_container_residue 1; fi

echo; echo "== 6. wheel: packaged Bash lab scripts from a clean venv"
rm -rf "$T/dist" && $PY -m build --wheel --outdir "$T/dist" > "$T/build.log" 2>&1; check build_wheel $?
wheel=$(find "$T/dist" -maxdepth 1 -name 'linuxforge-*.whl' | head -1)
if [[ -n "$wheel" ]] && python3 -m venv "$T/venv" && "$T/venv/bin/pip" install -q "$wheel"; then
    unzip -l "$wheel" | grep -c 'linuxforge/_bash_lab/.*\.sh$' | sed 's/^/packaged scripts in wheel: /'
    (cd "$T" && "$T/venv/bin/linuxforge" run EXP-045 --evidence-dir "$T/ev" > "$T/wheel_run.txt" 2>&1); rc=$?
    grep -E 'PASS|FAIL|ERROR' "$T/wheel_run.txt" | head -3 | redact
    check wheel_runs_packaged_script "$rc"
else
    check wheel_install 1
fi

echo
if [[ $FAIL -eq 0 ]]; then echo "G2 RESULT: all checks PASS"; else echo "G2 RESULT: at least one check FAILED"; fi
exit $FAIL
