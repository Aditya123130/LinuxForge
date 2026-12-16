#!/usr/bin/env bash
# LinuxForge 1.0 live-demo rehearsal (MDP p.21, REL-14/REL-16, A20). Runs the prescribed sequence with
# the project venv and prints a redacted, timed transcript:
#
#   bash scripts/demo.sh > docs/history/day7/demo_rehearsal_<date>.txt
#
#  1. doctor (read-only capability discovery);
#  2. filesystem and Bash tests: `run --suite filesystem`, `run --suite bash`;
#  3. lab up; HTTPS + verified certificate + database: EXP-034, EXP-035;
#  4. an owned web-service fault: FLT-01 (inject, detect, restore, verify HTTPS) and an owned process fault: FLT-02;
#  5. HTML evidence report of the FLT-01 bundle (verified first), then verify-evidence;
#  6. actual benchmark data: a short live BENCH-02 run (3 + 5 trials, not qualifying by design) and the
#     tracked qualifying campaigns' headline numbers;
#  7. `coverage` (planned vs implemented vs verified here);
#  8. lab down; no LinuxForge container left.
# Offline once the lab images exist (no pull, no package install). No sudo; rootless Docker only.
# Evidence goes to ./evidence/demo-<UTC stamp>/ (git-ignored).
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO" || exit 3
LF=.venv/bin/linuxforge
PY=.venv/bin/python
EV="evidence/demo-$(date -u +%Y%m%dT%H%M%SZ)"
T="$(mktemp -d)"
FAIL=0
START=$(date +%s)
trap 'rm -rf "$T"' EXIT
redact() { sed -e "s#$HOME#<home>#g" -e "s#$T#<tmp>#g" -e "s#\b$(id -un)\b#<user>#g" -e "s#$(hostname)#<host>#gi"; }
clock() { local s=$(( $(date +%s) - START )); printf '[t+%d:%02d]' $((s / 60)) $((s % 60)); }
step() { printf '\n%s $ %s\n' "$(clock)" "$*" | redact; }
run() { # run CMD...: show, execute, keep the exit code
    step "$*"
    "$@" 2>&1 | redact
    local rc=${PIPESTATUS[0]}
    echo "[exit $rc]"
    [[ $rc -eq 0 ]] || FAIL=1
    return 0
}
last_bundle() { find "$EV" -mindepth 1 -maxdepth 1 -type d -name '2*' -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-; }

echo "LinuxForge 1.0 demo rehearsal - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "commit: $(git rev-parse --short HEAD)  $($LF --version)  docker context: $(docker context show 2>/dev/null)"

echo; echo "## 1. Read-only capability discovery"
step "$LF doctor"
$LF doctor --json > "$T/doctor.json"; rc=$?
$PY -c "
import json, collections, sys
d = json.load(open(sys.argv[1]))
print('checks by state:', dict(collections.Counter(c['state'] for c in d['checks'])))
for c in d['checks']:
    if c['name'] in ('os_release', 'kernel', 'python', 'docker_rootless', 'cgroup_v2', 'package_manager', 'native_programs', 'non_root'):
        print(f\"  {c['name']:<16} {c['state']:<11} {c['detail']}\")" "$T/doctor.json" | redact
echo "[exit $rc]"; [[ $rc -eq 0 ]] || FAIL=1

echo; echo "## 2. Filesystem and Bash lab experiments (native, owned workspace)"
run "$LF" run --suite filesystem --evidence-dir "$EV"
run "$LF" run --suite bash --evidence-dir "$EV"

echo; echo "## 3. Default lab: HTTPS with a verified certificate, and the database"
run "$LF" lab up
run "$LF" run EXP-034 --evidence-dir "$EV"
run "$LF" run EXP-035 --evidence-dir "$EV"

echo; echo "## 4. Owned faults: inject, detect, restore, verify"
run "$LF" fault FLT-01 --evidence-dir "$EV"
flt01=$(last_bundle)
run "$LF" fault FLT-02 --evidence-dir "$EV"

echo; echo "## 5. HTML evidence report and integrity check (FLT-01 bundle)"
run "$LF" report "$flt01" -o "$T/flt01_report.html"
echo "report.html: $(wc -c < "$T/flt01_report.html") bytes, script tags: $(grep -ci '<script' "$T/flt01_report.html"), CSP: $(grep -c 'Content-Security-Policy' "$T/flt01_report.html")"
run "$LF" verify-evidence "$flt01"

echo; echo "## 6. Benchmarks: a short live run, then the tracked qualifying campaigns"
run "$LF" benchmark BENCH-02 --warmups 3 --repeat 5 --evidence-dir "$EV"
step "cat docs/evidence/benchmarks/INDEX.md (headline rows)"
grep -E '^\| BENCH-' docs/evidence/benchmarks/INDEX.md | cut -d'|' -f2,6,8

echo; echo "## 7. Honest coverage on this host"
run "$LF" coverage

echo; echo "## 8. Clean up"
run "$LF" lab down
r=$(docker --context rootless ps -a --filter label=io.linuxforge.owned=true -q 2>/dev/null | wc -l)
echo "LinuxForge containers left: $r"; [[ $r -eq 0 ]] || FAIL=1

total=$(( $(date +%s) - START ))
echo
echo "command execution time: $((total / 60)) min $((total % 60)) s (the 5-8 min of MDP p.21 is the narrated live demo; see docs/demo-runbook.md)"
if [[ $FAIL -eq 0 ]]; then echo "DEMO RESULT: every step exit 0"; else echo "DEMO RESULT: at least one step failed"; fi
exit $FAIL
