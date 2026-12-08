#!/usr/bin/env bash
# SCR-10 Fibonacci sequence with AWK (syllabus LAB10-h). Usage: awk_fibonacci.sh N   (1 <= N <= 78)
# Prints the first N terms on one line (starting 0 1 1 2 ...) and sequence=/count=/last= lines.
# N is capped at 78: every term up to F(77) is below 2^53, so awk's doubles stay exact.
set -euo pipefail

[[ $# -eq 1 && "$1" =~ ^[0-9]{1,3}$ ]] || { echo "usage: $0 N (1-78)" >&2; exit 2; }
n=$((10#$1))
(( n >= 1 && n <= 78 )) || { echo "error: N must be between 1 and 78" >&2; exit 2; }
awk -v n="$n" 'BEGIN {
    a = 0; b = 1; out = ""
    for (i = 1; i <= n; i++) { out = out (i > 1 ? " " : "") sprintf("%.0f", a); t = a + b; a = b; b = t }
    print out
    printf "sequence=%s\ncount=%d\n", out, n
    split(out, parts, " "); printf "last=%s\n", parts[n]
}'
