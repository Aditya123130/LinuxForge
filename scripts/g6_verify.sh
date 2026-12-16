#!/usr/bin/env bash
# LinuxForge G6 gate verification (Day 6: integration, negative, security and regression tests; clean
# installation; CI workflow locally; defects; SECURITY/LIMITATIONS/CHANGELOG). Prints a redacted record:
#
#   bash scripts/g6_verify.sh docs/history/day6/ci_local_<date>.txt > docs/history/day6/g6_verification_<date>.txt
#
#  1. defect register: no open Critical/High defect (ACCEPTANCE_CRITERIA G6, A10, A11);
#  2. make check with a JUnit report: collected / passed / failed / errors / skipped (TST-08), per marker,
#     VM-marked tests reported separately (TST-12);
#  3. make ci (the steps of .github/workflows/ci.yml, no Docker/VM): Docker and VM tests are counted as
#     deselected, never as passed (TST-14); the redacted log is kept (TST-13);
#  4. wheel + sdist built; wheel contents (catalogue, Bash lab scripts, Compose file, docs in the sdist) (PKG-03/10);
#  5. clean installation: the wheel on CPython 3.12, 3.13 and 3.14 (scripts/python_compat.sh: pinned deps,
#     non-Docker tests against the installed package, EXP-001/002/009 run + verified outside the checkout),
#     and the sdist on 3.14 (A01);
#  6. release documents present (PKG-10); no LinuxForge container left.
# Writes only to a temporary directory, ./build, ./dist and ./evidence (all git-ignored), plus the CI log
# path given as $1 (default: none). No sudo, no host changes, no network except pip's package index for the
# pinned dependency set.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO" || exit 3
PY=.venv/bin/python
CILOG="${1:-}"
T="$(mktemp -d)"
FAIL=0
trap 'rm -rf "$T"' EXIT
INTERP="$HOME/.local/share/linuxforge/python/interpreters"
redact() { sed -e "s#$HOME#<home>#g" -e "s#$T#<tmp>#g" -e "s#\b$(id -un)\b#<user>#g" -e "s#$(hostname)#<host>#gi"; }
check() { if [[ "$2" -eq 0 ]]; then echo "CHECK $1: PASS"; else echo "CHECK $1: FAIL (exit $2)"; FAIL=1; fi; }

echo "LinuxForge G6 verification - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "branch: $(git rev-parse --abbrev-ref HEAD)  commit: $(git rev-parse --short HEAD)  dirty: $([[ -n $(git status --porcelain -- . ':!docs/history/day6/g6_verification_*' ':!docs/history/day6/ci_local_*') ]] && echo yes || echo no)"
echo "python: $($PY --version)  linuxforge: $(.venv/bin/linuxforge --version)  docker context: $(docker context show 2>/dev/null)"

echo; echo "== 1. defect register (docs/traceability/DEFECT_CLOSURE_MATRIX.csv)"
$PY - <<'EOF'; check no_open_critical_high_defect $?
import csv, collections, sys
rows = list(csv.DictReader(open("docs/traceability/DEFECT_CLOSURE_MATRIX.csv", encoding="utf-8")))
by = collections.Counter((r["Severity"], r["Final status"]) for r in rows)
print("defects:", len(rows), dict(sorted(by.items())))
open_ = [r["Defect ID"] for r in rows if r["Final status"] != "CLOSED"]
bad = [r["Defect ID"] for r in rows if r["Final status"] != "CLOSED" and r["Severity"] in ("Critical", "High")]
print("not closed:", open_ or "none", "| open Critical/High:", bad or "none")
sys.exit(1 if bad else 0)
EOF

echo; echo "== 2. make check with test totals"
$PY -m pytest -p no:cacheprovider --collect-only -q > "$T/collect.txt" 2>&1
echo "collected: $(tail -1 "$T/collect.txt")"
for m in unit integration security regression cli recovery docker vm; do
    printf '  marker %-12s %s\n' "$m" "$($PY -m pytest -p no:cacheprovider --collect-only -q -m "$m" 2>/dev/null | tail -1)"
done
echo "  (markers overlap; vm-marked tests are reported separately here and run only in the disposable VM: none exist in 1.0)"
PYTEST_ADDOPTS="--junitxml=$T/junit.xml" make check > "$T/check.log" 2>&1; rc=$?
tail -1 "$T/check.log" | redact
grep -E '^TOTAL' "$T/check.log"
$PY - "$T/junit.xml" <<'EOF'
import sys, xml.etree.ElementTree as ET
r = ET.parse(sys.argv[1]).getroot()
s = r if r.tag == "testsuite" else r.find("testsuite")
t, f, e, k = (int(s.get(a, 0)) for a in ("tests", "failures", "errors", "skipped"))
print(f"junit: executed={t} passed={t - f - e - k} failed={f} errors={e} skipped={k}")
EOF
check make_check "$rc"

echo; echo "== 3. make ci (local run of the CI workflow's steps; no Docker, no VM)"
make clean > /dev/null 2>&1
make ci > "$T/ci.log" 2>&1; rc=$?
grep -E '(passed|failed|deselected).* in [0-9.]+s' "$T/ci.log" | redact
grep -E '^TOTAL' "$T/ci.log"
desel=$(grep -oE '[0-9]+ deselected' "$T/ci.log" | head -1)
echo "Docker/VM tests on the CI path: ${desel:-none} (deselected, not passed); hosted GitHub Actions: not queried here"
if [[ -n "$CILOG" ]]; then redact < "$T/ci.log" > "$CILOG"; echo "CI log kept: ${CILOG}"; fi
check make_ci "$rc"

echo; echo "== 4. build: wheel + sdist and their contents"
make clean > /dev/null 2>&1
$PY -m build > "$T/build.log" 2>&1; check build_wheel_sdist $?
find dist -maxdepth 1 -type f -printf '  %f\n'
$PY - <<'EOF'; check package_contents $?
import glob, sys, tarfile, zipfile
from pathlib import Path
w = set(zipfile.ZipFile(glob.glob("dist/linuxforge-*.whl")[0]).namelist())
want = {"linuxforge/_catalog/" + str(p.relative_to("experiments")) for p in Path("experiments").rglob("*.yaml")}
want |= {"linuxforge/_bash_lab/" + p.name for p in Path("scripts/bash_lab").glob("*.sh")}
want.add("linuxforge/_laboratories/compose.yaml")
missing = sorted(want - w)
exp = sum(1 for n in w if n.startswith("linuxforge/_catalog/") and "/EXP-" in n)
flt = sum(1 for n in w if n.startswith("linuxforge/_catalog/") and "/FLT-" in n)
sh = sum(1 for n in w if n.startswith("linuxforge/_bash_lab/") and n.endswith(".sh"))
print(f"wheel: {len(want)} expected data files, missing {missing or 'none'}; "
      f"{exp} EXP and {flt} FLT definitions, {sh} Bash lab scripts")
s = tarfile.open(glob.glob("dist/linuxforge-*.tar.gz")[0]).getnames()
docs = [d for d in ("README.md", "SECURITY.md", "docs/limitations.md", "CHANGELOG.md", "LICENSE") if any(n.endswith("/" + d) for n in s)]
print("sdist docs:", docs, "| test files in sdist:", sum(1 for n in s if "/tests/" in n and n.endswith(".py")))
sys.exit(0 if not missing and len(docs) == 5 else 1)
EOF

echo; echo "== 5. clean installation"
pys=()
for v in 3.12.16 3.13.18; do p="$INTERP/cpython-$v-linux-x86_64-gnu/bin/python${v%.*}"; [[ -x "$p" ]] && pys+=("$p"); done
pys+=("$(command -v python3)")
bash scripts/python_compat.sh "$T/compat" "${pys[@]}" > "$T/compat.log" 2>&1; rc=$?
grep -E '^=== CPython|passed|EXP-0|package:|result' "$T/compat.log" | redact
check wheel_install_py312_py313_py314 "$rc"
python3 -m venv "$T/sdist-venv" && "$T/sdist-venv/bin/pip" install -q --disable-pip-version-check dist/linuxforge-*.tar.gz > "$T/sdist.log" 2>&1
rc=$?
if [[ $rc -eq 0 ]]; then
    (cd "$T" && XDG_STATE_HOME="$T/s" "$T/sdist-venv/bin/linuxforge" run EXP-002 --evidence-dir "$T/sev" --json > "$T/sdist_run.json") && \
    b=$("$T/sdist-venv/bin/python" -c "import json,sys; print(json.load(open(sys.argv[1]))['evidence'])" "$T/sdist_run.json") && \
    "$T/sdist-venv/bin/linuxforge" verify-evidence "$b" | redact; rc=$?
    echo "sdist: $("$T/sdist-venv/bin/linuxforge" --version), EXP-002 run + verify exit $rc"
fi
check sdist_install_run_verify "$rc"

echo; echo "== 6. documents and residue"
missing=0
for d in README.md docs/architecture.md SECURITY.md CONTRIBUTING.md docs/limitations.md CHANGELOG.md LICENSE; do
    if [[ -s "$d" ]]; then echo "  present: $d"; else echo "  MISSING: $d"; missing=1; fi
done
if [[ -s docs/release/release-notes.md ]]; then
    echo "  present: docs/release/release-notes.md"
else
    echo "  pending: docs/release/release-notes.md (Day 7 deliverable; not a G6 check)"
fi
check release_documents "$missing"
r=$(docker --context rootless ps -a --filter label=io.linuxforge.owned=true -q 2>/dev/null | wc -l)
echo "LinuxForge containers=$r"
check final_no_residue "$(( r != 0 ))"
make clean > /dev/null 2>&1

echo
if [[ $FAIL -eq 0 ]]; then echo "G6 RESULT: all checks PASS"; else echo "G6 RESULT: at least one check FAILED"; fi
exit $FAIL
