#!/usr/bin/env bash
# SCR-05 Delete every line containing a word from a file (syllabus LAB10-c).
# Usage: delete_lines.sh WORD FILE
# WORD is matched literally (grep -F), so regex characters are harmless. FILE must be a regular
# file in the current directory tree (no absolute paths, no ".."). The original is replaced
# atomically via a temporary file in the same directory.
# Prints: removed=N, remaining=N. Exit 2 on bad input, 1 if FILE is missing.
set -euo pipefail

usage() { echo "usage: $0 WORD FILE" >&2; exit 2; }
[[ $# -eq 2 && -n "$1" ]] || usage
word=$1 file=$2
case "$file" in
    /*|*..*) echo "error: FILE must be a relative path without '..'" >&2; exit 2 ;;
esac
[[ -f "$file" && ! -L "$file" ]] || { echo "error: $file is not a regular file" >&2; exit 1; }
before=$(wc -l < "$file")
tmp=$(mktemp "./${file}.XXXXXX")  # ./ prefix: a FILE starting with '-' is never an option
trap 'rm -f -- "$tmp"' EXIT
# grep -v exits 1 when every line matched (no output): that is a valid result, not an error.
grep -vF -- "$word" "$file" > "$tmp" || [[ $? -eq 1 ]]
mv -- "$tmp" "$file"
trap - EXIT
after=$(wc -l < "$file")
echo "removed=$((before - after))"
echo "remaining=${after}"
