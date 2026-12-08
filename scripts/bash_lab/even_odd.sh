#!/usr/bin/env bash
# SCR-06 Even/odd checker (syllabus LAB10-d). Usage: even_odd.sh N [N...]
# Each N must be an integer (optionally negative). Prints "N is even|odd" per number and
# summary lines evens=, odds=. Exit 2 if any argument is not an integer.
# Concepts: positional parameters, for loop, regex test, arithmetic expansion, case.
set -euo pipefail

[[ $# -ge 1 ]] || { echo "usage: $0 N [N...]" >&2; exit 2; }
evens=0
odds=0
for n in "$@"; do
    if [[ ! "$n" =~ ^-?[0-9]{1,18}$ ]]; then
        echo "error: '$n' is not an integer" >&2
        exit 2
    fi
    case $(( 10#${n#-} % 2 )) in
        0) echo "$n is even"; evens=$((evens + 1)) ;;
        *) echo "$n is odd"; odds=$((odds + 1)) ;;
    esac
done
echo "evens=${evens}"
echo "odds=${odds}"
