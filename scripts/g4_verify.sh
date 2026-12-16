#!/usr/bin/env bash
# LinuxForge G4 gate verification (Day 4: fault injection and recovery). Re-runs every G4 check from
# scratch and prints a redacted record with exit codes:
#
#   bash scripts/g4_verify.sh > docs/history/day4/g4_verification_<date>.txt
#
#  1. make check (ruff, mypy --strict, ShellCheck + bash -n, matrices --check, full pytest incl. the
#     docker-marked FLT-10 and default-lab FLT-01 tests);
#  2. the recovery-engine and fault-operation tests by name: failed recovery -> FAIL, failed cleanup ->
#     FAIL, interrupted run -> cleaned up, unconfirmed/undetected fault -> FAIL, D4-DEF-001 regression;
#  3. `linuxforge fault --list` (fixed plan FLT-01..10, honest implementation state);
#  4. `lab up` from a clean state, `run --suite day4` (FLT-07, 06, 02, 10, 01) through the CLI,
#     verify-evidence + separated confirmation/detection/restoration/cleanup timings per bundle +
#     a leak scan, the lab still serves HTTPS (EXP-034) after FLT-01, `lab down`, label-based residue
#     check for lab and run containers and for owned loopback responders;
#  5. repeatability: `run --suite faults` (class A) twice more, timings printed per run.
# Lab state goes to a temporary XDG_STATE_HOME; evidence to ./evidence/ (git-ignored). Rootless Docker
# only. No sudo, no host network/firewall/account/storage changes, no prune.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO" || exit 3
PY=.venv/bin/python
LF=.venv/bin/linuxforge
T="$(mktemp -d)"
FAIL=0
DOCKER=(docker --context rootless)

redact() { sed -e "s#$HOME#<home>#g" -e "s#$T#<tmp>#g" -e "s#\b$(id -un)\b#<user>#g" -e "s#$(hostname)#<host>#gi"; }
check() { # check NAME RC
    if [[ "$2" -eq 0 ]]; then echo "CHECK $1: PASS"; else echo "CHECK $1: FAIL (exit $2)"; FAIL=1; fi
}
residue() { # lab containers, lab networks, per-run containers
    local c n r
    c=$("${DOCKER[@]}" ps -a --filter label=io.linuxforge.lab=default -q | wc -l)
    n=$("${DOCKER[@]}" network ls --filter label=io.linuxforge.lab=default -q | wc -l)
    r=$("${DOCKER[@]}" ps -a --filter label=io.linuxforge.owned=true --filter label=io.linuxforge.run -q | wc -l)
    echo "$c $n $r"
}
responders() { pgrep -u "$(id -u)" -f '^(/usr/bin/)?nc -l -k 127\.0\.0\.1 19[0-4][0-9][0-9]$' | wc -l; }
# shellcheck disable=SC2329  # invoked by the EXIT trap
cleanup_on_exit() {
    # only ever removes a lab this script brought up (its state lives under $T)
    if [[ -f "$T/state/linuxforge/lab/lab.json" ]]; then XDG_STATE_HOME="$T/state" $LF lab down > /dev/null 2>&1; fi
    rm -rf "$T"
}
trap cleanup_on_exit EXIT

# print_bundles FILE: verify-evidence + timings + leak scan for every run listed in a suite JSON
print_bundles() {
    local ok=0 bad=0 leaks=0 timing_bad=0 run_id
    for run_id in $($PY -c "import json,sys; print(' '.join(m['run_id'] for m in json.load(open(sys.argv[1]))['members']))" "$1"); do
        if $LF verify-evidence "evidence/$run_id" > /dev/null 2>&1; then ok=$((ok + 1)); else bad=$((bad + 1)); echo "  verify failed: $run_id"; fi
        if ! $PY - "evidence/$run_id" <<'EOF' | redact; then timing_bad=$((timing_bad + 1)); fi
import json, sys
from pathlib import Path
b = Path(sys.argv[1])
res = json.loads((b / "result.json").read_text())
rec = json.loads((b / "recovery.json").read_text())
t = rec.get("timings_seconds", {})
need = ("confirmation", "detection", "restoration", "cleanup")
print(f"  {res['experiment']['id'] if isinstance(res.get('experiment'), dict) else res.get('experiment')} "
      f"{res.get('status')} run={b.name} detected={rec.get('detected')} recovered={rec.get('recovered')} "
      f"attempts={rec.get('attempts_used')} cleanup_verified={rec.get('cleanup', {}).get('verified')} "
      + " ".join(f"{k}={t[k] * 1000:.1f}ms" for k in need if k in t))
sys.exit(0 if all(k in t and t[k] >= 0 for k in need) and rec.get("recovered") else 1)
EOF
        if grep -rqE 'PRIVATE KEY|BEGIN CERTIFICATE' "evidence/$run_id" \
           || { [[ -f "$T/state/linuxforge/lab/db_app_password" ]] && grep -rqF -f "$T/state/linuxforge/lab/db_app_password" "evidence/$run_id"; } \
           || grep -rqiF "$(hostname)" "evidence/$run_id" \
           || grep -rqw "$(id -un)" "evidence/$run_id"; then
            leaks=$((leaks + 1)); echo "  leak found in: $run_id"
        fi
    done
    echo "bundles verified=$ok failed=$bad; missing/negative timings or not recovered=$timing_bad; leaks=$leaks"
    [[ $bad -eq 0 && $timing_bad -eq 0 && $leaks -eq 0 && $ok -ge $2 ]]
}

echo "LinuxForge G4 verification - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "branch: $(git rev-parse --abbrev-ref HEAD)  commit: $(git rev-parse --short HEAD)  dirty: $([[ -n $(git status --porcelain -- . ':!docs/history/day4/g4_verification_*') ]] && echo yes || echo no)"
echo "python: $($PY --version)  linuxforge: $($LF --version)  docker context: rootless"

read -r c n r <<< "$(residue)"
if [[ "$c" -ne 0 || "$n" -ne 0 || "$r" -ne 0 ]]; then
    echo "LinuxForge containers/networks already exist (lab $c/$n, run containers $r); clean up first"
    check precondition_clean 1
    exit 1
fi

echo; echo "== 1. make check"
make check > "$T/check.log" 2>&1; rc=$?
grep -E '^(All checks passed|Success:|[0-9]+ passed|TOTAL|=+ .* (passed|failed).* =+$)' "$T/check.log" | redact
grep -E 'SKIPPED' "$T/check.log" | redact | head -10
check make_check "$rc"

echo; echo "== 2. recovery engine and fault operation tests"
$PY -m pytest -v -p no:cacheprovider tests/integration/test_recovery_engine.py tests/unit/test_fault_operations.py \
    -k 'failure_is_fail or cleanup_failure or interrupt or unconfirmed or undetected or d4_def_001 or retired or baseline or timings' \
    2>&1 | grep -E '(PASSED|FAILED|ERROR)' | sed -E 's#^tests/##; s# +\[ *[0-9]+%\]##' | redact
$PY -m pytest -q -p no:cacheprovider tests/integration/test_recovery_engine.py tests/unit/test_fault_operations.py 2>&1 | tail -1 | redact
check recovery_and_fault_tests "${PIPESTATUS[0]}"

echo; echo "== 3. fault --list"
$LF fault --list --json > "$T/list.json"; rc=$?
$PY - "$T/list.json" <<'EOF'; rc2=$?
import json, sys
rows = json.load(open(sys.argv[1]))
for e in rows:
    print(f"  {e['id']} {e['state']:11} class {e['env_class']}  {e['title']}")
impl = [e["id"] for e in rows if e["state"] == "implemented"]
print(f"implemented: {len(impl)} {impl}; invalid: {[e['id'] for e in rows if e['state'] == 'invalid']}")
sys.exit(0 if len(rows) == 10 and len(impl) >= 5 and not any(e["error"] for e in rows) else 1)
EOF
check fault_list "$(( rc | rc2 ))"

echo; echo "== 4. day4 suite through the CLI with the default lab up"
export XDG_STATE_HOME="$T/state"
$LF lab up --json > "$T/up.json" 2> "$T/up.err"; rc=$?
$PY -c "import json,sys; d=json.load(open(sys.argv[1])); s=d.get('state') or {}; print(f\"lab up ok={d.get('ok')} lab_id={s.get('lab_id')} ready={s.get('ready')}\")" "$T/up.json" | redact
check lab_up "$rc"
$LF run --suite day4 --json > "$T/suite.json" 2> "$T/suite.err"; rc=$?
echo "linuxforge run --suite day4: exit $rc"
$PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(f\"suite_run_id={d.get('suite_run_id')} status={d.get('status')} residue={d.get('residue')}\")" "$T/suite.json"
check suite_day4 "$rc"
print_bundles "$T/suite.json" 5; check day4_evidence_timings_no_leaks $?
$LF lab status --json > "$T/status.json"; rc=$?
$PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(f\"after FLT-01: up={d['up']} running={sorted(c['name'] for c in d['containers'] if c['state']=='running')}\"); sys.exit(0 if d['up'] else 1)" "$T/status.json"
check lab_up_after_flt01 "$(( rc | $? ))"
$LF run EXP-034 --json > "$T/exp034.json" 2>&1; rc=$?
$PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(f\"EXP-034 after FLT-01: {d['status']} run={d['run_id']}\")" "$T/exp034.json"
check https_after_flt01 "$rc"
$LF lab down --json > "$T/down.json"; rc=$?
$PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(f\"lab down verified={d['verified']} remaining={d['remaining']}\")" "$T/down.json"
check lab_down "$rc"
unset XDG_STATE_HOME

echo; echo "== 5. repeatability: run --suite faults (class A) twice more"
for i in 1 2; do
    $LF run --suite faults --json > "$T/faults$i.json" 2> "$T/faults$i.err"; rc=$?
    echo "run $i: exit $rc"
    print_bundles "$T/faults$i.json" 3; rc2=$?
    check "suite_faults_repeat_$i" "$(( rc | rc2 ))"
done

read -r c n r <<< "$(residue)"
p=$(responders)
echo "final: lab containers=$c networks=$n run containers=$r owned loopback responders=$p"
if [[ "$c" -eq 0 && "$n" -eq 0 && "$r" -eq 0 && "$p" -eq 0 ]]; then check final_no_residue 0; else check final_no_residue 1; fi

echo
if [[ $FAIL -eq 0 ]]; then echo "G4 RESULT: all checks PASS"; else echo "G4 RESULT: at least one check FAILED"; fi
exit $FAIL
