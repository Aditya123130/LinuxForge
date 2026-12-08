#!/usr/bin/env bash
# Shell constructs tour used by EXP-043 and EXP-044 (SCR-COV): variables, positional parameters,
# functions with return codes, if/elif/else, case, for, while, until, arithmetic, arrays,
# parameter expansion, redirection, pipes and sed.
# Usage: bash_constructs.sh NAME COUNT    (COUNT 1-10)
set -euo pipefail

usage() { echo "usage: $0 NAME COUNT(1-10)" >&2; exit 2; }
[[ $# -eq 2 ]] || usage
name=$1 count=$2
[[ "$name" =~ ^[A-Za-z][A-Za-z0-9_-]{0,20}$ && "$count" =~ ^([1-9]|10)$ ]] || usage

# Functions and return codes
is_even() { (( $1 % 2 == 0 )); }
classify() {
    if (( $1 < 0 )); then echo negative
    elif (( $1 == 0 )); then echo zero
    elif (( $1 < 10 )); then echo small
    else echo large
    fi
}

echo "argc=$#"
echo "script=$(basename "$0")"
echo "name_upper=${name^^}"
echo "name_length=${#name}"
echo "default_value=${UNSET_VARIABLE:-fallback}"

# for loop over a range with if/else via a function's exit status
evens=()
for (( i = 1; i <= count; i++ )); do
    if is_even "$i"; then evens+=("$i"); fi
done
echo "evens=${evens[*]:-none}"

# while loop: sum 1..count
sum=0 i=1
while (( i <= count )); do sum=$((sum + i)); i=$((i + 1)); done
echo "sum=${sum}"

# until loop: smallest power of two >= count
p=1
until (( p >= count )); do p=$((p * 2)); done
echo "power_of_two=${p}"

# case on a computed word
case $(classify "$count") in
    small) echo "size=small" ;;
    large) echo "size=large" ;;
    *) echo "size=other" ;;
esac

# Redirection, pipes and sed: write lines, transform with sed, count with wc
tmp=$(mktemp)
trap 'rm -f -- "$tmp"' EXIT
printf 'line %s\n' $(seq 1 "$count") > "$tmp"
echo "sed_last=$(sed -n '$s/line/item/p' "$tmp")"
echo "piped_count=$(grep -c line "$tmp" | tr -d ' ')"

# Return codes: a failing command inside if does not abort under set -e
if grep -q nomatch "$tmp"; then echo "grep_status=0"; else echo "grep_status=$?"; fi
classify -5 >/dev/null; echo "last_status=$?"
