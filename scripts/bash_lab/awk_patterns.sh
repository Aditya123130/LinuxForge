#!/usr/bin/env bash
# SCR-11 Print patterns with AWK (syllabus LAB10-i). Usage: awk_patterns.sh triangle|pyramid|numbers ROWS
# ROWS is 1..20. triangle: "*", "**", ...; pyramid: centred odd-width rows; numbers: "1", "1 2", ...
# Prints the pattern followed by rows= and stars= (or numbers=) totals. Exit 2 on bad input.
set -euo pipefail

usage() { echo "usage: $0 triangle|pyramid|numbers ROWS(1-20)" >&2; exit 2; }
[[ $# -eq 2 && "$2" =~ ^[0-9]{1,2}$ ]] || usage
kind=$1 rows=$((10#$2))
(( rows >= 1 && rows <= 20 )) || usage
case "$kind" in
    triangle|pyramid|numbers) ;;
    *) usage ;;
esac
awk -v kind="$kind" -v rows="$rows" 'BEGIN {
    total = 0
    for (i = 1; i <= rows; i++) {
        line = ""
        if (kind == "triangle") { for (j = 1; j <= i; j++) line = line "*"; total += i }
        else if (kind == "pyramid") {
            for (j = 1; j <= rows - i; j++) line = line " "
            for (j = 1; j <= 2 * i - 1; j++) line = line "*"
            total += 2 * i - 1
        } else { for (j = 1; j <= i; j++) line = line (j > 1 ? " " : "") j; total += i }
        print line
    }
    printf "rows=%d\n%s=%d\n", rows, (kind == "numbers" ? "numbers" : "stars"), total
}'
