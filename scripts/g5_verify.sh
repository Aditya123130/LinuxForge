#!/usr/bin/env bash
# LinuxForge G5 gate verification (Day 5: benchmarks, HTML report, coverage, freeze). Re-runs every
# G5 check and prints a redacted record with exit codes:
#
#   bash scripts/g5_verify.sh > docs/history/day5/g5_verification_<date>.txt
#
#  1. make check (ruff, mypy --strict, ShellCheck + bash -n, matrices --check, full pytest incl. docker);
#  2. report-escaping and benchmark tests by name (P99 refusal, failed trials kept, tamper detection);
#  3. the tracked Day 5 campaign directories (docs/evidence/benchmarks/): integrity, 3 warm-ups + 30
#     measured rows each in trials.csv, PASS and qualifying;
#  4. the three minimum campaigns (BENCH-01, 03, 06) re-run now on this commit, 3 + 30 each;
#  5. `run --suite virtualization` (EXP-053, EXP-054) + verify-evidence;
#  6. `linuxforge report` of a fresh bundle: no script, CSP present; `linuxforge coverage --json`;
#  7. the wheel in a throwaway venv outside the repository: run EXP-001, report it, BENCH-08 (3 + 3).
# Evidence goes to ./evidence/ (git-ignored) except the wheel check (temporary). Rootless Docker only.
# No sudo, no host network/firewall/account/storage changes, no prune.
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
residue() { "${DOCKER[@]}" ps -a --filter label=io.linuxforge.owned=true -q | wc -l; }
trap 'rm -rf "$T"' EXIT

# campaign_table DIR...: integrity + row counts + headline numbers of campaign directories
campaign_table() {
    $PY - "$@" <<'EOF'
import csv, json, sys
from pathlib import Path
bad = 0
for d in map(Path, sys.argv[1:]):
    c = json.loads((d / "campaign.json").read_text())
    rows = list(csv.DictReader((d / "trials.csv").open()))
    warm = sum(r["phase"] == "warmup" for r in rows)
    meas = sum(r["phase"] == "measured" for r in rows)
    s = {x["metric"]: x for x in c["summary"]}
    head = "overhead_ms" if "overhead_ms" in s else ("downtime_ms" if "downtime_ms" in s else "total_ms")
    h = s.get(head, {})
    ok = c["status"] == "PASS" and c["qualifying"] and warm >= 3 and meas >= 30
    bad += not ok
    print(f"  {c['bench_id']} {c['campaign_id']} {c['status']} qualifying={c['qualifying']} warmups={warm} "
          f"measured={meas} failed={c['failed_trials']} {head}: median={h.get('median')} p95={h.get('p95')} "
          f"min={h.get('min')} max={h.get('max')} n={h.get('n')}")
sys.exit(1 if bad else 0)
EOF
}

echo "LinuxForge G5 verification - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "branch: $(git rev-parse --abbrev-ref HEAD)  commit: $(git rev-parse --short HEAD)  dirty: $([[ -n $(git status --porcelain -- . ':!docs/history/day5/g5_verification_*') ]] && echo yes || echo no)"
echo "python: $($PY --version)  linuxforge: $($LF --version)  docker context: rootless"

echo; echo "== 1. make check"
make check > "$T/check.log" 2>&1; rc=$?
grep -E '^(All checks passed|Success:|[0-9]+ passed|TOTAL|=+ .* (passed|failed).* =+$)' "$T/check.log" | redact
grep -E 'SKIPPED' "$T/check.log" | redact | head -10
check make_check "$rc"

echo; echo "== 2. report escaping and benchmark method tests"
$PY -m pytest -v -p no:cacheprovider tests/security/test_report_escaping.py tests/unit/test_benchmark.py 2>&1 \
    | grep -E '(PASSED|FAILED|ERROR)' | sed -E 's#^tests/##; s# +\[ *[0-9]+%\]##' | redact
$PY -m pytest -q -p no:cacheprovider tests/security/test_report_escaping.py tests/unit/test_benchmark.py 2>&1 | tail -1 | redact
check report_and_benchmark_tests "${PIPESTATUS[0]}"

echo; echo "== 3. tracked Day 5 campaigns (docs/evidence/benchmarks)"
n=0; bad=0
for d in docs/evidence/benchmarks/*/; do
    n=$((n + 1))
    if ! $LF verify-evidence "$d" > /dev/null 2>&1; then bad=$((bad + 1)); echo "  verify failed: $d"; fi
done
echo "campaign directories=$n integrity failures=$bad"
check tracked_campaigns_integrity "$(( bad != 0 || n < 3 ))"
# shellcheck disable=SC2046
campaign_table $(ls -d docs/evidence/benchmarks/*/); check tracked_campaigns_qualifying $?

echo; echo "== 4. minimum campaigns re-run on this commit (BENCH-01, BENCH-03, BENCH-06)"
dirs=()
bad=0
for b in BENCH-01 BENCH-03 BENCH-06; do
    $LF benchmark "$b" --json > "$T/$b.json" 2> "$T/$b.err"; rc=$?
    echo "$b: exit $rc"
    check "campaign_$b" "$rc"
    dirs+=("$($PY -c "import json,sys; print(json.load(open(sys.argv[1]))['path'])" "$T/$b.json")")
done
campaign_table "${dirs[@]}" | redact; check fresh_campaigns_qualifying "${PIPESTATUS[0]}"
for d in "${dirs[@]}"; do $LF verify-evidence "$d" > /dev/null 2>&1 || bad=$((bad + 1)); done
check fresh_campaigns_integrity "$bad"

echo; echo "== 5. run --suite virtualization (EXP-053, EXP-054)"
$LF run --suite virtualization --json > "$T/virt.json" 2> "$T/virt.err"; rc=$?
$PY - "$T/virt.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
print(f"suite_run_id={d.get('suite_run_id')} status={d.get('status')} residue={d.get('residue')}")
for m in d["members"]:
    print(f"  {m['experiment']} {m['status']} run={m['run_id']} assertions={m['assertions']} cleanup_verified={m['cleanup_verified']}")
EOF
check suite_virtualization "$rc"
ok=0
for run_id in $($PY -c "import json,sys; print(' '.join(m['run_id'] for m in json.load(open(sys.argv[1]))['members']))" "$T/virt.json"); do
    $LF verify-evidence "evidence/$run_id" > /dev/null 2>&1 && ok=$((ok + 1))
done
echo "bundles verified=$ok"
check virtualization_evidence "$(( ok != 2 ))"

echo; echo "== 6. report and coverage"
run_id=$($PY -c "import json,sys; print(json.load(open(sys.argv[1]))['members'][1]['run_id'])" "$T/virt.json")
$LF report "evidence/$run_id" -o "$T/report.html" 2> /dev/null; rc=$?
scripts=$(grep -ci '<script' "$T/report.html"); csp=$(grep -c "Content-Security-Policy" "$T/report.html")
echo "report.html bytes=$(wc -c < "$T/report.html") script_tags=$scripts csp_meta=$csp"
check report_renders_safely "$(( rc != 0 || scripts != 0 || csp != 1 ))"
$LF coverage --json > "$T/cov.json"; rc=$?
$PY -c "
import json,sys; d=json.load(open(sys.argv[1])); t=d['totals']
print('coverage:', {k: t[k] for k in ('experiment','fault')}, t['syllabus']['ids_referenced_by_an_item_verified_here'], 'syllabus IDs referenced by items verified here')" "$T/cov.json"
check coverage_command "$rc"

echo; echo "== 7. wheel: run, report and benchmark from a clean venv outside the repository"
rm -rf "$T/dist" && $PY -m build --wheel --outdir "$T/dist" > "$T/build.log" 2>&1; check build_wheel $?
wheel=$(find "$T/dist" -maxdepth 1 -name 'linuxforge-*.whl' | head -1)
if [[ -n "$wheel" ]] && python3 -m venv "$T/venv" && "$T/venv/bin/pip" install -q "$wheel"; then
    (
        cd "$T" || exit 3
        export XDG_STATE_HOME="$T/wstate"
        "$T/venv/bin/linuxforge" run EXP-001 --evidence-dir "$T/ev" --json > "$T/w_run.json" || exit 1
        b=$("$T/venv/bin/python" -c "import json,sys; print(json.load(open(sys.argv[1]))['evidence'])" "$T/w_run.json")
        "$T/venv/bin/linuxforge" report "$b" --format json > "$T/w_report.json" || exit 1
        "$T/venv/bin/linuxforge" benchmark BENCH-08 --repeat 3 --warmups 3 --evidence-dir "$T/ev" --json > "$T/w_bench.json" 2>/dev/null || exit 1
    ); rc=$?
    $PY -c "import json,sys; d=json.load(open(sys.argv[1])); print('wheel run', d['experiment'], d['status'], 'report.html in bundle:', __import__('os').path.exists(d['evidence']+'/report.html'))" "$T/w_run.json" 2>/dev/null
    $PY -c "import json,sys; d=json.load(open(sys.argv[1])); print('wheel benchmark', d['bench_id'], d['status'], 'qualifying', d['qualifying'], '(3 trials: not qualifying by design)')" "$T/w_bench.json" 2>/dev/null
    check wheel_run_report_benchmark "$rc"
else
    check wheel_install 1
fi

r=$(residue)
echo "final: LinuxForge containers=$r"
check final_no_residue "$(( r != 0 ))"

echo
if [[ $FAIL -eq 0 ]]; then echo "G5 RESULT: all checks PASS"; else echo "G5 RESULT: at least one check FAILED"; fi
exit $FAIL
