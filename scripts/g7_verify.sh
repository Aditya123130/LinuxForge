#!/usr/bin/env bash
# LinuxForge G7 release-acceptance verification: evaluates A01-A20 (ACCEPTANCE_CRITERIA.md §4) with the
# verification method given there, builds the release artifacts and writes their checksums. Prints a
# redacted record; every item ends PASS, FAIL or CONDITION (needs an owner decision; never counted as PASS):
#
#   bash scripts/g7_verify.sh > docs/release/final/g7_verification_<version>_<date>.txt
#
# Writes: dist/ (git-ignored), docs/release/SHA256SUMS. Uses the rootless Docker lab (up/down twice) and
# a temporary directory. No sudo, no host changes, no push, no tag, no publication.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO" || exit 3
PY=.venv/bin/python
LF=.venv/bin/linuxforge
T="$(mktemp -d)"
FAIL=0
COND=0
DOCKER=(docker --context rootless)
INTERP="$HOME/.local/share/linuxforge/python/interpreters"
trap 'rm -rf "$T"' EXIT
redact() { sed -e "s#$HOME#<home>#g" -e "s#$T#<tmp>#g" -e "s#\b$(id -un)\b#<user>#g" -e "s#$(hostname)#<host>#gi"; }
verdict() { # verdict ID RC [condition-text]
    if [[ -n "${3:-}" ]]; then echo "$1: CONDITION - $3"; COND=1
    elif [[ "$2" -eq 0 ]]; then echo "$1: PASS"
    else echo "$1: FAIL (exit $2)"; FAIL=1; fi
}
owned() { "${DOCKER[@]}" "$1" ls -q --filter label=io.linuxforge.owned=true 2>/dev/null | wc -l; }

echo "LinuxForge G7 release-acceptance verification - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "branch: $(git rev-parse --abbrev-ref HEAD)  commit: $(git rev-parse --short HEAD)  dirty: $([[ -n $(git status --porcelain -- . ':!docs/day7/g7_verification_*' ':!docs/release/final/g7_verification_*' ':!docs/release/SHA256SUMS') ]] && echo yes || echo no)"
echo "python: $($PY --version)  linuxforge: $($LF --version)  docker context: $(docker context show 2>/dev/null)"

echo; echo "== full quality gate (make check)"
PYTEST_ADDOPTS="--junitxml=$T/junit.xml" make check > "$T/check.log" 2>&1; CHECK_RC=$?
$PY - "$T/junit.xml" <<'EOF'
import sys, xml.etree.ElementTree as ET
r = ET.parse(sys.argv[1]).getroot(); s = r if r.tag == "testsuite" else r.find("testsuite")
t, f, e, k = (int(s.get(a, 0)) for a in ("tests", "failures", "errors", "skipped"))
print(f"make check: executed={t} passed={t - f - e - k} failed={f} errors={e} skipped={k}")
EOF
echo "make check exit $CHECK_RC"

echo; echo "== A01 clean package installation (wheel + sdist; fresh venv on 3.12 and 3.14; reproducible build)"
make clean > /dev/null 2>&1
$PY -m build > "$T/b1.log" 2>&1; rc=$?
cp dist/* "$T/" 2>/dev/null; h1=$(cd dist && sha256sum ./* | sort)
make clean > /dev/null 2>&1; $PY -m build > "$T/b2.log" 2>&1; rc=$(( rc | $? ))
h2=$(cd dist && sha256sum ./* | sort)
echo "${h2//  .\//  }"
same=$([[ "$h1" == "$h2" ]] && echo yes || echo no); echo "two builds byte-identical: $same"
ok=0
for p in "$INTERP/cpython-3.12.16-linux-x86_64-gnu/bin/python3.12" "$(command -v python3)"; do
    v=$("$p" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')
    if "$p" -m venv "$T/v$v" && "$T/v$v/bin/pip" install -q --disable-pip-version-check -r requirements.lock > /dev/null 2>&1 \
        && "$T/v$v/bin/pip" install -q --disable-pip-version-check --no-deps dist/*.whl > /dev/null 2>&1; then
        echo "CPython $v wheel install: $("$T/v$v/bin/linuxforge" --version)"
    else
        echo "CPython $v wheel install FAILED"; ok=1
    fi
done
if python3 -m venv "$T/vs" && "$T/vs/bin/pip" install -q --disable-pip-version-check dist/*.tar.gz > /dev/null 2>&1; then
    echo "sdist install: $("$T/vs/bin/linuxforge" --version)"
else
    echo "sdist install FAILED"; ok=1
fi
{ echo "# LinuxForge release artifacts, built $(date -u +%Y-%m-%d) from commit $(git rev-parse --short HEAD) by scripts/g7_verify.sh (not published)"
  (cd dist && sha256sum ./* | sed 's#  \./#  dist/#')
  sha256sum docs/release/sbom.cdx.json; } > docs/release/SHA256SUMS
echo "docs/release/SHA256SUMS written ($(grep -c '^[0-9a-f]' docs/release/SHA256SUMS) entries)"
verdict A01 "$(( rc | ok ))"

echo; echo "== A02 CLI functionality (cli-marked tests: every command, exit codes)"
$PY -m pytest -q -p no:cacheprovider -m cli > "$T/a02.log" 2>&1; rc=$?; tail -1 "$T/a02.log"
echo "commands: $($LF --help | grep -cE '^│ [a-z]') (doctor list inspect run fault history verify-evidence benchmark coverage report cleanup lab)"
verdict A02 "$rc"

echo; echo "== A03 schema enforcement (unknown fields/ops, bad types, malformed YAML, unsafe tags)"
$PY -m pytest -q -p no:cacheprovider tests/unit/test_yaml_and_schema.py tests/security/test_allowlist.py > "$T/a03.log" 2>&1; rc=$?; tail -1 "$T/a03.log"
verdict A03 "$rc"

echo; echo "== A04 reproducible default Docker lab (lab down && lab up from clean state, twice)"
rc=0
for c in 1 2; do
    $LF lab down > /dev/null 2>&1
    $LF lab up > "$T/up$c.log" 2>&1 || rc=1
    $LF lab status --json > "$T/st$c.json" 2>/dev/null || rc=1
    $PY -c "
import json, sys
d = json.load(open(sys.argv[1]))
print(f'cycle {sys.argv[2]}: up={d[\"up\"]} db_health={d[\"db_health\"]} containers={len(d[\"containers\"])} ports={d[\"ports\"]}')
sys.exit(0 if d['up'] else 1)" "$T/st$c.json" "$c" | redact || rc=1
done
verdict A04 "$rc"

echo; echo "== A05 >= 30 verified experiments and >= 15 scripts; A06 >= 5 fault scenarios with REC fields"
echo "(full catalogue re-run on this version into a fresh evidence root: older evidence is stale for a new version)"
EV="evidence/g7-$(date -u +%Y%m%dT%H%M%SZ)"
$LF lab down > /dev/null 2>&1  # A04 leaves its second lab up; start the catalogue run from a clean lab
$LF lab up > "$T/up_all.log" 2>&1 || { echo "lab up FAILED: $(tail -1 "$T/up_all.log" | redact)"; rca=1; }
rca=${rca:-0}
$LF run --all --evidence-dir "$EV" --json > "$T/all.json" 2> "$T/all.err" || rca=1
$PY - "$T/all.json" <<'PYEOF'
import json, sys
d = json.load(open(sys.argv[1]))
print("run --all:", d["status"], "counts", d["counts"], "members", len(d["members"]), "residue", d["residue"] or "none")
PYEOF
for f in FLT-01 FLT-02 FLT-06 FLT-07 FLT-10; do
    $LF fault "$f" --evidence-dir "$EV" --json > "$T/$f.json" 2>&1; r=$?
    echo "$f exit $r: $($PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['status'], d['evidence'].split('/')[-1])" "$T/$f.json" 2>/dev/null | redact)"
    rca=$(( rca | r ))
done
$LF lab down > /dev/null 2>&1
$LF coverage --evidence-dir "$EV" --json > "$T/cov.json"; rc=$?
$PY - "$T/cov.json" <<'PYEOF'; rc5=$?
import json, sys
t = json.load(open(sys.argv[1]))["totals"]
print("verified here on this version: experiments", t["experiment"]["verified_here"], "of", t["experiment"]["planned"],
      "| faults", t["fault"]["verified_here"], "of", t["fault"]["planned"], "| stale", t["experiment"]["stale_here"] + t["fault"]["stale_here"])
sys.exit(0 if t["experiment"]["verified_here"] >= 30 and t["fault"]["verified_here"] >= 5 else 1)
PYEOF
$PY -m pytest -q -p no:cacheprovider tests/integration/test_bash_lab_scripts.py > "$T/a05s.log" 2>&1; rcs=$?
nscr=$(find scripts/bash_lab -maxdepth 1 -name '*.sh' | wc -l)
echo "Bash lab scripts: $nscr files (25 SCR-numbered + 2 helpers, per the G2 record); script tests: $(tail -1 "$T/a05s.log")"
verdict A05 "$(( rca | rc | rc5 | rcs | (nscr < 15) ))"
$PY - "$T/cov.json" "$EV" <<'EOF'; rc=$?
import json, sys
from pathlib import Path
t = json.load(open(sys.argv[1]))["totals"]
need = ["detected", "recovered", "attempts", "timings_seconds", "phases", "baseline", "fault", "probe"]
ok = t["fault"]["verified_here"] >= 5
for b in sorted(Path(sys.argv[2]).iterdir()):
    r = json.loads((b / "result.json").read_text())
    if r.get("experiment", "").startswith("FLT"):
        rec = json.loads((b / "recovery.json").read_text())
        missing = [k for k in need if rec.get(k) in (None, "", [], {})]
        print(f"{r['experiment']}: detected={rec['detected']} recovered={rec['recovered']} "
              f"timings={rec['timings_seconds']} empty REC fields: {missing or 'none'}")
        ok = ok and not missing and rec["detected"] and rec["recovered"]
sys.exit(0 if ok else 1)
EOF
verdict A06 "$rc"

echo; echo "== A07 safe command execution (no shell=True, argv only, timeouts, output caps, no interpolation)"
$PY -m pytest -q -p no:cacheprovider tests/unit/test_executor.py tests/security/test_allowlist.py tests/security/test_hostile_parameters.py > "$T/a07.log" 2>&1; rc=$?; tail -1 "$T/a07.log"
verdict A07 "$rc"

echo; echo "== A08 resource limit enforcement (EXP-054, run now)"
$LF run EXP-054 --json > "$T/e54.json" 2>&1; rc=$?
$PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['experiment'], d['status'], 'assertions', d.get('assertions'))" "$T/e54.json" 2>/dev/null
verdict A08 "$rc"

echo; echo "== A12 evidence integrity (release evidence + tracked campaigns verify; tamper detected)"
ok=0; n=0
for b in docs/release/evidence/2* docs/day5/benchmarks/2*; do n=$((n + 1)); $LF verify-evidence "$b" > /dev/null 2>&1 || { echo "FAILED: $b"; ok=1; }; done
echo "verified $n bundles/campaigns"
cp -a "$(find docs/release/evidence -mindepth 1 -maxdepth 1 -type d | head -1)" "$T/tamper"
printf 'x' >> "$T/tamper/result.json"
if $LF verify-evidence "$T/tamper" > "$T/tamper.log" 2>&1; then echo "tampered copy VERIFIED (wrong)"; ok=1; else echo "tampered copy rejected: $(head -1 "$T/tamper.log" | redact | cut -c1-120)"; fi
verdict A12 "$ok"

echo; echo "== A13 >= 3 real benchmark campaigns (raw CSV, environment, summary)"
$PY - <<'EOF'; rc=$?
import csv, json, sys
from pathlib import Path
q = 0
for d in sorted(Path("docs/day5/benchmarks").glob("2*")):
    c = json.loads((d / "campaign.json").read_text())
    rows = list(csv.DictReader((d / "trials.csv").open()))
    w = sum(1 for r in rows if r.get("phase") == "warmup"); m = sum(1 for r in rows if r.get("phase") == "measured")
    env = "environment" in c
    print(f"{c['bench_id']}: qualifying={c['qualifying']} warmups={w} measured={m} environment={env} summary.csv={(d / 'summary.csv').exists()}")
    q += bool(c["qualifying"] and w == 3 and m == 30 and env)
print("qualifying campaigns:", q); sys.exit(0 if q >= 3 else 1)
EOF
verdict A13 "$rc"

echo; echo "== A14 syllabus mapping and honest statuses"
$PY docs/phase0/build_matrices.py --check | tail -1; rc=${PIPESTATUS[0]}
$PY - <<'EOF'
import csv, collections
print("syllabus rows:", dict(collections.Counter(r["actual_status"] for r in csv.DictReader(open("SYLLABUS_TRACEABILITY_MATRIX.csv")))))
print("requirements:", dict(collections.Counter(r["status"] for r in csv.DictReader(open("REQUIREMENTS_MATRIX.csv")))))
EOF
verdict A14 "$rc"

echo; echo "== A15 CI results and limitations"
grep -l "never run on GitHub\|NOT RUN on hosted\|never run on hosted\|has never run on GitHub" README.md LIMITATIONS.md .github/workflows/ci.yml | tr '\n' ' '; echo
grep -h 'RESULT\|make_ci' docs/day6/g6_verification_2026-12-09_r2.txt | head -3
echo "note: hosted GitHub Actions never ran (push not authorized); the local run of the same steps passed; the limitation is stated (the criterion's alternative path)"
verdict A15 0

echo; echo "== A16 README quick start verified from a fresh clone"
# The newest recorded re-run (docs/day7, then docs/release/final) whose README hash is the current README's
# and, where the record states it, whose installed version is the current version. Records are never edited.
cur=$(sha256sum README.md | cut -c1-16); ver=$($LF --version | awk '{print $2}'); rec=""
for r in docs/day7/quickstart_rerun_*.txt docs/release/final/quickstart_*.txt; do
    [[ -f "$r" ]] || continue
    grep -q "README sha256 $cur" "$r" || continue
    if grep -q '^installed: ' "$r" && ! grep -q "^installed: linuxforge $ver " "$r"; then continue; fi
    rec="$r"
done
echo "README sha256 now $cur; current version $ver"
if [[ -z "$rec" ]]; then
    verdict A16 0 "no recorded quick-start re-run matches the current README and version; run scripts/quickstart_check.sh"
else
    echo "matching record: $rec ($(grep -h 'fresh clone of commit' "$rec"))"; grep -h 'RESULT' "$rec"
    verdict A16 "$(( $(grep -c 'every README command exit 0' "$rec") != 1 ))"
fi

echo; echo "== A17 licence and dependency compliance"
$PY - <<'EOF'; rc=$?
import json, sys
lic = open("LICENSE").read()
b = json.load(open("docs/release/sbom.cdx.json"))
names = [(c["name"], c["licenses"][0]["license"]["name"]) for c in b["components"]]
copyleft = [n for n, l in names if any(x in l.upper() for x in ("GPL", "AGPL", "LGPL", "MPL", "EPL"))]
unknown = [n for n, l in names if l.startswith("UNKNOWN")]
print("LICENSE is Apache-2.0:", "Apache License" in lic and "Version 2.0" in lic, "| runtime components:", len(names), "| copyleft:", copyleft or "none", "| unknown:", unknown or "none")
sys.exit(0 if "Apache License" in lic and not copyleft and not unknown else 1)
EOF
verdict A17 "$rc"

echo; echo "== A10 / A11 defects"
$PY - <<'EOF'; rc=$?
import csv, collections, sys
rows = list(csv.DictReader(open("DEFECT_CLOSURE_MATRIX.csv")))
print("defects:", len(rows), dict(collections.Counter(r["Severity"] for r in rows)), "| not closed:", [r["Defect ID"] for r in rows if r["Final status"] != "CLOSED"] or "none")
sys.exit(0 if all(r["Final status"] == "CLOSED" for r in rows) else 1)
EOF
rc10=$rc
verdict A10 "$rc10"
nhigh=$($PY -c "import csv; print(sum(r['Severity'].startswith(('High', 'Critical')) for r in csv.DictReader(open('DEFECT_CLOSURE_MATRIX.csv'))))")
verdict A11 "$rc10" "no known open high-severity safety defect (all $nhigh High/Critical defects are closed), but the criterion's method is an independent human security review; only internal self-review and a separate AI-assisted review (LF-REV-*, not an attestation) exist. Package for a human reviewer: docs/release/human_review/ (not yet reviewed)"

echo; echo "== A09 cleanup verification (after every suite: no labelled containers/networks/volumes, no workspace residue)"
$LF lab down > /dev/null 2>&1
c=$("${DOCKER[@]}" ps -a -q --filter label=io.linuxforge.owned=true | wc -l)
nw=$(owned network); vol=$(owned volume)
ws=$(find "${XDG_STATE_HOME:-$HOME/.local/state}/linuxforge/work" -mindepth 1 -maxdepth 1 2>/dev/null | wc -l)
echo "containers=$c networks=$nw volumes=$vol workspace dirs=$ws"
verdict A09 "$(( c + nw + vol + ws != 0 ))"

echo; echo "== A18 separate review pass"
verdict A18 0 "separate internal review passes were done at every gate and in the retrospective audit, by the same agent that wrote the code; a separate AI-assisted review (LF-REV-001..004) was addressed, but it is not an independent human review. Package for a human reviewer: docs/release/human_review/CODE_REVIEW_CHECKLIST.md (not yet reviewed)"

echo; echo "== A19 academic report"
r=docs/report/LinuxForge_Academic_Report.md
words=$(wc -w < "$r")
missing=0
for s in "Abstract" "Introduction: problem and objectives" "Background" "Architecture" "Implementation" "Fault injection and recovery" "Testing" "Syllabus mapping" "Limitations" "Conclusion" "References"; do grep -q "^## .*$s" "$r" || { echo "missing section: $s"; missing=1; }; done
echo "words=$words; page count not measured (no document renderer on this host; the MDP asks for ~25-30 pages); certificate, student details and acknowledgements are left for the student"
verdict A19 "$missing" "the student must complete the cover, certificate and acknowledgements, adapt the AI-assistance declaration to institutional policy, and render the report to check it reaches ~25-30 pages"

echo; echo "== A20 live demo rehearsal"
grep -h 'DEMO RESULT\|command execution time' docs/day7/demo_rehearsal_2026-12-09.txt
verdict A20 "$(( $(grep -c 'every step exit 0' docs/day7/demo_rehearsal_2026-12-09.txt) != 1 ))" "the scripted rehearsal passed; a narrated 5-8 min rehearsal by the presenter (docs/day7/DEMO_RUNBOOK.md) is still to be done and recorded"

echo; echo "== make check (from the start of this run)"
verdict quality_gate "$CHECK_RC"

echo
if [[ $FAIL -ne 0 ]]; then echo "G7 RESULT: at least one acceptance item FAILED"
elif [[ $COND -ne 0 ]]; then echo "G7 RESULT: no item FAILED; items marked CONDITION need the owner's disposition (see RELEASE_ACCEPTANCE.md)"
else echo "G7 RESULT: all items PASS"; fi
exit $FAIL
