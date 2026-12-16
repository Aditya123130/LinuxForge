#!/usr/bin/env bash
# A16: re-run the README quick start from a fresh clone of this repository's HEAD. Prints a redacted
# transcript with exit codes:
#
#   bash scripts/quickstart_check.sh > docs/release/final/quickstart_<version>_<date>.txt
#
# The clone (local, `git clone` of this checkout: no network for the source) and its venv live in a
# temporary directory. pip fetches the pinned set from the package index (or its cache). The commands are
# exactly the README's, in order. The lab part builds the images with `make lab-images` (rootless
# daemon, cached layers), brings the lab up, runs the day3 suite and FLT-01, and takes the lab down.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$(mktemp -d)"
FAIL=0
trap 'rm -rf "$T"' EXIT
redact() { sed -e "s#$HOME#<home>#g" -e "s#$T#<tmp>#g" -e "s#\b$(id -un)\b#<user>#g" -e "s#$(hostname)#<host>#gi"; }
run() {
    printf '\n$ %s\n' "$*" | redact
    "$@" > "$T/out" 2>&1
    local rc=$?
    tail -n "${TAIL:-15}" "$T/out" | redact
    echo "[exit $rc]"
    [[ $rc -eq 0 ]] || FAIL=1
}

echo "README quick-start re-run - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
git clone -q "$REPO" "$T/LinuxForge" || exit 3
cd "$T/LinuxForge" || exit 3
echo "fresh clone of commit $(git rev-parse --short HEAD); README sha256 $(sha256sum README.md | cut -c1-16)"

TAIL=2 run python3 -m venv .venv
TAIL=3 run .venv/bin/python -m pip install -r requirements.lock
TAIL=3 run .venv/bin/python -m pip install -e . --no-deps
echo "installed: $(.venv/bin/linuxforge --version 2>/dev/null) (version of the clone; informational, not a README command)"
TAIL=6 run .venv/bin/linuxforge doctor
run .venv/bin/linuxforge run EXP-001
run .venv/bin/linuxforge fault FLT-07
# shellcheck disable=SC2012  # exactly the README command
bundle=$(ls -d evidence/2*/ | tail -1)
run .venv/bin/linuxforge verify-evidence "$bundle"
run .venv/bin/linuxforge report "$bundle" -o report.html
run .venv/bin/linuxforge coverage --html overview.html
echo "report.html: $(wc -c < report.html) bytes; overview.html: $(wc -c < overview.html) bytes"
TAIL=3 run make lab-images
TAIL=8 run .venv/bin/linuxforge lab up
TAIL=12 run .venv/bin/linuxforge run --suite day3
run .venv/bin/linuxforge fault FLT-01
TAIL=4 run .venv/bin/linuxforge lab down
echo "LinuxForge containers left: $(docker --context rootless ps -a --filter label=io.linuxforge.owned=true -q | wc -l)"

echo
if [[ $FAIL -eq 0 ]]; then echo "QUICK START RESULT: every README command exit 0"; else echo "QUICK START RESULT: at least one command failed"; fi
exit $FAIL
