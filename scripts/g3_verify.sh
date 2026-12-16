#!/usr/bin/env bash
# LinuxForge G3 gate verification (Day 3). Re-runs every G3 check from scratch and prints a redacted
# record with exit codes:
#
#   bash scripts/g3_verify.sh > docs/history/day3/g3_verification_<date>.txt
#
#  1. make check (ruff, mypy --strict, ShellCheck + bash -n, matrices --check, full pytest incl. the
#     docker-marked default-lab tests);
#  2. the compose-file safety tests and the lab package unit tests;
#  3. two cycles from a clean state through the CLI: `lab up`, `lab status` (every published port on
#     127.0.0.1, backend network internal), cycle 1 runs `run --suite day3` + history + verify-evidence
#     + a credential leak scan of the bundles, then `lab down` and a label-based residue check;
#  4. the built wheel in a throwaway venv brings the lab up from outside the repository, runs EXP-034
#     and takes the lab down again.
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
lab_residue() { # prints counts of labelled lab containers and networks
    local c n
    c=$("${DOCKER[@]}" ps -a --filter label=io.linuxforge.lab=default -q | wc -l)
    n=$("${DOCKER[@]}" network ls --filter label=io.linuxforge.lab=default -q | wc -l)
    echo "$c $n"
}
# shellcheck disable=SC2329  # invoked by the EXIT trap
cleanup_on_exit() {
    # only ever removes a lab this script brought up (its state lives under $T)
    if [[ -f "$T/state/linuxforge/lab/lab.json" ]]; then XDG_STATE_HOME="$T/state" $LF lab down > /dev/null 2>&1; fi
    if [[ -f "$T/wstate/linuxforge/lab/lab.json" ]]; then XDG_STATE_HOME="$T/wstate" "$T/venv/bin/linuxforge" lab down > /dev/null 2>&1; fi
    rm -rf "$T"
}
trap cleanup_on_exit EXIT

echo "LinuxForge G3 verification - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "branch: $(git rev-parse --abbrev-ref HEAD)  commit: $(git rev-parse --short HEAD)  dirty: $([[ -n $(git status --porcelain -- . ':!docs/history/day3/g3_verification_*') ]] && echo yes || echo no)"
echo "python: $($PY --version)  linuxforge: $($LF --version)  docker context: rootless"

read -r c n <<< "$(lab_residue)"
if [[ "$c" -ne 0 || "$n" -ne 0 ]]; then
    echo "a LinuxForge lab is already up ($c containers, $n networks); take it down first (linuxforge lab down)"
    check precondition_no_lab_up 1
    exit 1
fi

echo; echo "== 1. make check"
make check > "$T/check.log" 2>&1; rc=$?
grep -E '^(All checks passed|Success:|[0-9]+ passed|TOTAL|=+ .* (passed|failed).* =+$)' "$T/check.log" | redact
grep -E 'SKIPPED' "$T/check.log" | redact | head -10
check make_check "$rc"

echo; echo "== 2. compose safety and lab unit tests"
$PY -m pytest -q -p no:cacheprovider tests/security/test_lab_compose.py tests/unit/test_lab_package.py 2>&1 | tail -1 | redact
check lab_static_and_unit_tests "${PIPESTATUS[0]}"

export XDG_STATE_HOME="$T/state"
for cycle in 1 2; do
    echo; echo "== 3.$cycle lab up/down cycle $cycle from a clean state"
    read -r c n <<< "$(lab_residue)"
    echo "before: lab containers=$c networks=$n state_dir=$([[ -e $T/state/linuxforge/lab ]] && echo present || echo absent)"
    $LF lab up --json > "$T/up$cycle.json" 2> "$T/up$cycle.err"; rc=$?
    $PY - "$T/up$cycle.json" <<'EOF' | redact
import json, sys
d = json.load(open(sys.argv[1]))
s = d.get("state") or {}
p = s.get("plan", {})
print(f"lab up ok={d.get('ok')} lab_id={s.get('lab_id')} ready={s.get('ready')}")
print(f"plan: frontend={p.get('frontend_subnet')} backend={p.get('backend_subnet')} ports http={p.get('http_port')} https={p.get('https_port')} ssh={p.get('ssh_port')}")
EOF
    check "lab_up_cycle_$cycle" "$rc"
    $LF lab status --json > "$T/status$cycle.json"; rc=$?
    $PY - "$T/status$cycle.json" <<'EOF'; rc2=$?
import json, sys
d = json.load(open(sys.argv[1]))
ports = d["ports"]
running = sorted(c["name"] for c in d["containers"] if c["state"] == "running")
print(f"status up={d['up']} running={running} db_health={d['db_health']}")
for b in ports:
    print(f"  published {b['container']} {b['port']} -> {b['host_ip']}:{b['host_port']}")
ok = d["up"] and len(ports) == 3 and all(b["host_ip"] == "127.0.0.1" for b in ports)
sys.exit(0 if ok else 1)
EOF
    check "lab_status_and_loopback_ports_cycle_$cycle" "$(( rc | rc2 ))"
    internal=$("${DOCKER[@]}" network inspect --format '{{.Name}} internal={{.Internal}}' linuxforge_frontend linuxforge_backend 2>&1)
    echo "$internal"
    if grep -q 'linuxforge_backend internal=true' <<< "$internal"; then check "backend_internal_cycle_$cycle" 0; else check "backend_internal_cycle_$cycle" 1; fi

    if [[ $cycle -eq 1 ]]; then
        $LF run --suite day3 --json > "$T/suite.json" 2> "$T/suite.err"; rc=$?
        echo "linuxforge run --suite day3: exit $rc"
        check suite_day3 "$rc"
        suite_id=$($PY -c "import json,sys; print(json.load(open(sys.argv[1])).get('suite_run_id',''))" "$T/suite.json")
        echo "suite_run_id=$suite_id"
        $LF history --suite-run "$suite_id" --limit 100 --json > "$T/hist.json"; check history_query $?
        $PY - "$T/hist.json" <<'EOF' | redact
import collections, json, sys
rows = json.load(open(sys.argv[1]))
rows = rows if isinstance(rows, list) else rows.get("runs", [])
print(f"history rows={len(rows)} statuses={dict(collections.Counter(r['status'] for r in rows))}")
for r in sorted(rows, key=lambda r: r["experiment_id"]):
    print(f"  {r['experiment_id']} {r['status']:5} {r['backend']:6} run={r['run_id']} cleanup_verified={r['cleanup_verified']}")
EOF
        ok=0; bad=0; leaks=0
        for run_id in $($PY -c "import json,sys; d=json.load(open(sys.argv[1])); d=d if isinstance(d,list) else d.get('runs',[]); print(' '.join(r['run_id'] for r in d))" "$T/hist.json"); do
            if $LF verify-evidence "evidence/$run_id" > /dev/null 2>&1; then ok=$((ok + 1)); else bad=$((bad + 1)); echo "  verify failed: $run_id"; fi
            if grep -rqE 'PRIVATE KEY|BEGIN CERTIFICATE' "evidence/$run_id" \
               || grep -rqF -f "$T/state/linuxforge/lab/db_app_password" "evidence/$run_id" \
               || grep -rqF "$(hostname)" "evidence/$run_id" \
               || grep -rqw "$(id -un)" "evidence/$run_id"; then
                leaks=$((leaks + 1)); echo "  leak found in: $run_id"
            fi
        done
        echo "evidence bundles verified=$ok failed=$bad; bundles with key/cert/password/host/user leaks=$leaks"
        if [[ $bad -eq 0 && $ok -ge 5 ]]; then check evidence_verified 0; else check evidence_verified 1; fi
        if [[ $leaks -eq 0 && $ok -ge 5 ]]; then check evidence_no_secrets 0; else check evidence_no_secrets 1; fi
    fi

    $LF lab down --json > "$T/down$cycle.json"; rc=$?
    $PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(f\"lab down verified={d['verified']} remaining={d['remaining']} state_removed={d['state_removed']}\")" "$T/down$cycle.json"
    check "lab_down_cycle_$cycle" "$rc"
    read -r c n <<< "$(lab_residue)"
    echo "after: lab containers=$c networks=$n state_dir=$([[ -e $T/state/linuxforge/lab ]] && echo present || echo absent)"
    if [[ "$c" -eq 0 && "$n" -eq 0 && ! -e "$T/state/linuxforge/lab" ]]; then check "no_residue_cycle_$cycle" 0; else check "no_residue_cycle_$cycle" 1; fi
done
unset XDG_STATE_HOME

echo; echo "== 4. wheel: lab up, EXP-034, lab down from a clean venv outside the repository"
rm -rf "$T/dist" && $PY -m build --wheel --outdir "$T/dist" > "$T/build.log" 2>&1; check build_wheel $?
wheel=$(find "$T/dist" -maxdepth 1 -name 'linuxforge-*.whl' | head -1)
if [[ -n "$wheel" ]] && python3 -m venv "$T/venv" && "$T/venv/bin/pip" install -q "$wheel"; then
    unzip -l "$wheel" | grep -c 'linuxforge/_laboratories/compose.yaml' | sed 's/^/packaged compose files in wheel: /'
    (
        cd "$T" || exit 3
        export XDG_STATE_HOME="$T/wstate"
        "$T/venv/bin/linuxforge" lab up > "$T/wheel_up.txt" 2>&1 || exit 1
        "$T/venv/bin/linuxforge" run EXP-034 --evidence-dir "$T/ev" > "$T/wheel_run.txt" 2>&1; r=$?
        "$T/venv/bin/linuxforge" lab down > "$T/wheel_down.txt" 2>&1 || exit 1
        exit $r
    ); rc=$?
    head -1 "$T/wheel_up.txt" | redact
    grep -E 'PASS|FAIL|ERROR' "$T/wheel_run.txt" | head -2 | redact
    grep -E 'verified clean' "$T/wheel_down.txt" | redact
    check wheel_lab_up_exp034_down "$rc"
else
    check wheel_install 1
fi
read -r c n <<< "$(lab_residue)"
echo "final: lab containers=$c networks=$n"
if [[ "$c" -eq 0 && "$n" -eq 0 ]]; then check final_no_residue 0; else check final_no_residue 1; fi

echo
if [[ $FAIL -eq 0 ]]; then echo "G3 RESULT: all checks PASS"; else echo "G3 RESULT: at least one check FAILED"; fi
exit $FAIL
