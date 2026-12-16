#!/usr/bin/env bash
# LinuxForge G1 gate verification: the command list of docs/history/development/DAY_01_EXECUTION_PLAN.md ("G1 verification
# script"), scripted for requalification. Prints a redacted record with exit codes:
#
#   bash scripts/g1_verify.sh > docs/history/hardening/g1_requalification_<date>.txt
#
#  1. a fresh venv outside the repository; `pip install -e .` of this checkout;
#  2. --version, --help, list;
#  3. run EXP-001 --dry-run (writes nothing), run EXP-001, verify-evidence of that bundle;
#  4. EXP-002 and EXP-009 (the other Day 1 experiments) run and verify;
#  5. doctor (read-only);
#  6. the project test suite (pytest -q, Docker tests included when the rootless daemon is up).
# Evidence goes to a temporary evidence root. No sudo, no host changes.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO" || exit 3
T="$(mktemp -d)"
FAIL=0
trap 'rm -rf "$T"' EXIT
redact() { sed -e "s#$HOME#<home>#g" -e "s#$T#<tmp>#g" -e "s#\b$(id -un)\b#<user>#g" -e "s#$(hostname)#<host>#gi"; }
check() { if [[ "$2" -eq 0 ]]; then echo "CHECK $1: PASS"; else echo "CHECK $1: FAIL (exit $2)"; FAIL=1; fi; }

echo "# G1 requalification - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "# source: $(git rev-parse HEAD) (branch $(git rev-parse --abbrev-ref HEAD)); tree $(git status --porcelain | wc -l | tr -d ' ') modified path(s)"

echo; echo "== 1. fresh venv, editable install"
python3 -m venv "$T/venv" && "$T/venv/bin/pip" install -q -e . > "$T/pip.log" 2>&1; check install $?
LF="$T/venv/bin/linuxforge"

echo; echo "== 2. version, help, list"
"$LF" --version; check version $?
"$LF" --help > /dev/null; check help $?
"$LF" list --json > "$T/list.json"; rc=$?
python3 -c "import json,sys; d=json.load(open(sys.argv[1])); import collections; print('catalogue:', dict(collections.Counter(e['state'] for e in d)))" "$T/list.json"
check list "$rc"

echo; echo "== 3. EXP-001: dry run, run, verify"
export XDG_STATE_HOME="$T/state"
"$LF" run EXP-001 --dry-run --evidence-dir "$T/ev" --json > "$T/dry.json"; rc=$?
n=$(find "$T/ev" -mindepth 1 -maxdepth 1 2>/dev/null | wc -l)
echo "dry run exit=$rc bundles_written=$n"
check dry_run_writes_nothing "$(( rc != 0 || n != 0 ))"
for e in EXP-001 EXP-002 EXP-009; do
    "$LF" run "$e" --evidence-dir "$T/ev" --json > "$T/$e.json"; rc=$?
    python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['experiment'], d['status'], 'run', d['run_id'], 'cleanup_verified', d['cleanup_verified'])" "$T/$e.json"
    check "run_$e" "$rc"
    b=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['evidence'])" "$T/$e.json")
    "$LF" verify-evidence "$b" | redact; check "verify_$e" "${PIPESTATUS[0]}"
done

echo; echo "== 4. doctor (read-only)"
"$LF" doctor --json > "$T/doctor.json"; rc=$?
python3 -c "
import json,sys; d=json.load(open(sys.argv[1])); import collections
print('doctor checks:', dict(collections.Counter(c['state'] for c in d['checks'])))" "$T/doctor.json" 2>/dev/null
check doctor "$rc"
unset XDG_STATE_HOME

echo; echo "== 5. test suite"
.venv/bin/python -m pytest -q -p no:cacheprovider > "$T/pytest.log" 2>&1; rc=$?
tail -1 "$T/pytest.log" | redact
check pytest "$rc"

echo
if [[ $FAIL -eq 0 ]]; then echo "G1 RESULT: all checks PASS"; else echo "G1 RESULT: at least one check FAILED"; fi
exit $FAIL
