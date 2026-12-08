#!/usr/bin/env bash
# SCR-09 Count characters, words and lines with AWK (syllabus LAB10-g).
# Usage: awk_count.sh FILE      (or "-" to read standard input)
# Characters include the newline of each line, matching `wc -m` for text files.
# Prints: lines=, words=, chars=. Exit 2 on bad input, 1 if FILE is unreadable.
set -euo pipefail

[[ $# -eq 1 ]] || { echo "usage: $0 FILE|-" >&2; exit 2; }
if [[ "$1" != "-" && ! -r "$1" ]]; then
    echo "error: cannot read $1" >&2
    exit 1
fi
# A relative operand such as "n=1" would be taken by awk as a variable assignment (and "-x" style names
# are fragile too), so relative files are passed as ./NAME; "-" still means standard input.
src=$1
if [[ "$src" != "-" && "$src" != /* ]]; then src="./$src"; fi
awk '
    { lines++; words += NF; chars += length($0) + 1 }
    END { printf "lines=%d\nwords=%d\nchars=%d\n", lines, words, chars }
' "$src"
