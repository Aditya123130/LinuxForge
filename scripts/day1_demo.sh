#!/usr/bin/env bash
# LinuxForge Day 1 end-to-end demonstration from a clean virtual environment.
#
#   bash scripts/day1_demo.sh [WHEEL]        (default: newest dist/linuxforge-*.whl)
#
# 1. creates a throwaway venv under a mktemp directory and installs ONLY the built wheel;
# 2. runs --version, doctor, list, inspect, dry run, EXP-001, EXP-002 and EXP-009 from outside the repo;
# 3. verifies every new evidence bundle, then tampers with a COPY and shows verification failing;
# 4. runs controlled negative checks (unknown experiment, unsafe YAML, traversal in SHA256SUMS);
# 5. prints every exit code. Evidence is written to ./evidence/ in the repository (git-ignored).
# Output is redacted (home path, user, host). Nothing outside the temp dir and ./evidence is written;
# no sudo, no network changes, no Docker or VM actions.
set -u
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WHEEL="${1:-$(find "$REPO/dist" -maxdepth 1 -name 'linuxforge-*.whl' -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -1 | cut -d' ' -f2-)}"
[[ -f "$WHEEL" ]] || { echo "no wheel found; run 'make build' first" >&2; exit 2; }
EVID="$REPO/evidence"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT

redact() { sed -e "s#$HOME#<home>#g" -e "s#$T#<tmp>#g" -e "s#\b$(id -un)\b#<user>#g" -e "s#$(hostname)#<host>#gi"; }
step() { printf '\n$ %s\n' "$*" | redact; }
run() { step "$*"; "$@" 2>&1 | redact; local rc=${PIPESTATUS[0]}; echo "[exit $rc]"; return 0; }

echo "LinuxForge Day 1 clean-install demo - $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "wheel: $(basename "$WHEEL")  sha256: $(sha256sum "$WHEEL" | cut -d' ' -f1)"
if ! { python3 -m venv "$T/venv" && "$T/venv/bin/pip" install -q "$WHEEL"; }; then echo "install failed"; exit 3; fi
echo "installed into a fresh venv: $("$T/venv/bin/python" --version)"
LF="$T/venv/bin/linuxforge"
cd "$T" || exit 3   # run outside the repository: the packaged catalogue must be used

run "$LF" --version
run "$LF" doctor --no-docker
run "$LF" list
run "$LF" inspect EXP-001
run "$LF" run EXP-002 --dry-run
mkdir -p "$EVID"
before=$(find "$EVID" -maxdepth 1 -name '2*' | sort)
run "$LF" run EXP-001 --evidence-dir "$EVID"
run "$LF" run EXP-002 --evidence-dir "$EVID"
run "$LF" run EXP-009 --evidence-dir "$EVID"
new=$(comm -13 <(echo "$before") <(find "$EVID" -maxdepth 1 -name '2*' | sort))
for b in $new; do run "$LF" verify-evidence "$b"; done

first=$(echo "$new" | head -1)
if [[ -n "$first" ]]; then
  cp -a "$first" "$T/tampered"
  printf 'forged,1,ms\n' >>"$T/tampered/metrics.csv"
  step "# tamper: appended a forged row to metrics.csv in a COPY of $(basename "$first")"
  run "$LF" verify-evidence "$T/tampered"
  cp -a "$first" "$T/traversal"
  printf '%064d  ../escape\n' 0 >>"$T/traversal/SHA256SUMS"
  step "# tamper: appended a '../escape' entry to SHA256SUMS in another copy"
  run "$LF" verify-evidence "$T/traversal"
  step "# original bundle after the tamper tests"
  run "$LF" verify-evidence "$first"
fi

mkdir -p "$T/cat/system"
printf 'schema_version: 1\nid: EXP-001\nname: x\nevil: !!python/object/apply:os.system [id]\n' >"$T/cat/system/EXP-001.yaml"
step "# negative: unsafe YAML tag in an overridden catalogue"
LINUXFORGE_CATALOG="$T/cat" "$LF" run EXP-001 2>&1 | redact; echo "[exit ${PIPESTATUS[0]}]"
run "$LF" run EXP-060
run "$LF" inspect "../../etc/passwd"
echo; echo "new evidence bundles:"; for b in $new; do echo "  ${b#"$REPO"/}"; done
