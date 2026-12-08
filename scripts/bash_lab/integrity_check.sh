#!/usr/bin/env bash
# SCR-19 File integrity with SHA-256. Usage:
#   integrity_check.sh create MANIFEST FILE [FILE...]   record checksums (MANIFEST must not exist)
#   integrity_check.sh verify MANIFEST                  re-check every recorded file
# Paths must be relative, without '..'. Prints: files=N, then for verify ok=N, failed=N,
# status=intact|modified. Exit 1 if any file changed or is missing, 2 on bad input.
set -euo pipefail

usage() { echo "usage: $0 create MANIFEST FILE... | verify MANIFEST" >&2; exit 2; }
safe() { case "$1" in /*|*..*|"") return 1 ;; esac; }
[[ $# -ge 2 ]] || usage
mode=$1 manifest=$2
safe "$manifest" || usage
case "$mode" in
    create)
        shift 2
        [[ $# -ge 1 ]] || usage
        [[ ! -e "$manifest" ]] || { echo "error: $manifest already exists" >&2; exit 2; }
        for f in "$@"; do
            safe "$f" || usage
            [[ -f "$f" && ! -L "$f" ]] || { echo "error: $f is not a regular file" >&2; exit 2; }
        done
        sha256sum -- "$@" > "$manifest"
        echo "files=$#"
        ;;
    verify)
        [[ $# -eq 2 && -f "$manifest" ]] || usage
        total=$(wc -l < "$manifest")
        if out=$(sha256sum --check --strict -- "$manifest" 2>&1); then rc=0; else rc=1; fi
        ok=$(grep -c ': OK$' <<<"$out" || true)
        echo "$out" | grep -v ': OK$' || true
        echo "files=${total}"
        echo "ok=${ok}"
        echo "failed=$(( total - ok ))"
        if (( rc == 0 )); then echo "status=intact"; else echo "status=modified"; exit 1; fi
        ;;
    *) usage ;;
esac
