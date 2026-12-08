#!/usr/bin/env bash
# SCR-25 Cleanup of generated files. Usage: cleanup.sh DIR PATTERN [--apply]
# Lists regular files directly inside DIR (relative path, no '..') whose names match the glob
# PATTERN ([A-Za-z0-9*?._-] only). Without --apply nothing is deleted (dry run). Never recurses,
# never follows symlinks, never deletes directories.
# Prints each candidate, then matched=N, deleted=N, mode=dry-run|apply. Exit 2 on bad input.
set -euo pipefail

usage() { echo "usage: $0 DIR PATTERN [--apply]" >&2; exit 2; }
[[ $# -eq 2 || $# -eq 3 ]] || usage
dir=$1 pattern=$2 apply=no
case "$dir" in /*|*..*|"") usage ;; esac
[[ "$pattern" =~ ^[A-Za-z0-9*?._-]{1,32}$ ]] || usage
if [[ $# -eq 3 ]]; then [[ "$3" == "--apply" ]] || usage; apply=yes; fi
[[ -d "$dir" && ! -L "$dir" ]] || { echo "error: $dir is not a directory" >&2; exit 2; }
matched=0 deleted=0
while IFS= read -r -d '' f; do
    echo "candidate: ${f#./}"
    matched=$((matched + 1))
    if [[ "$apply" == yes ]]; then rm -f -- "$f"; deleted=$((deleted + 1)); fi
done < <(find "./$dir" -mindepth 1 -maxdepth 1 -type f -name "$pattern" -print0 | sort -z)  # ./: never a predicate
echo "matched=${matched}"
echo "deleted=${deleted}"
if [[ "$apply" == yes ]]; then echo "mode=apply"; else echo "mode=dry-run"; fi
