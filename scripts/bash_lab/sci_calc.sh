#!/usr/bin/env bash
# SCR-12 Scientific calculator (syllabus CP-01). Uses `bc -l` at scale=12, rounded to 6 decimals.
# Usage: sci_calc.sh OP A [B]
#   binary: add sub mul div pow mod     unary: sqrt sin cos tan ln exp abs fact
# Angles are in degrees for sin/cos/tan. fact needs an integer 0..20.
# Prints: result=VALUE (integers for mod/fact, otherwise rounded to 6 decimals). Exit 2 on bad input, 1 on a math error
# (division by zero, sqrt/ln of a negative number, tan at 90 degrees).
set -euo pipefail

usage() { echo "usage: $0 add|sub|mul|div|pow|mod A B  |  sqrt|sin|cos|tan|ln|exp|abs|fact A" >&2; exit 2; }
num='^-?[0-9]+([.][0-9]+)?$'
[[ $# -ge 2 ]] || usage
op=$1 a=$2 b=${3:-}
[[ "$a" =~ $num ]] || usage
calc() { BC_LINE_LENGTH=0 bc -l <<<"scale=12; $1"; }
fail() { echo "error: $1" >&2; exit 1; }
case "$op" in
    add|sub|mul|div|pow|mod)
        [[ $# -eq 3 && "$b" =~ $num ]] || usage
        case "$op" in
            add) r=$(calc "$a + $b") ;;
            sub) r=$(calc "$a - $b") ;;
            mul) r=$(calc "$a * $b") ;;
            div) [[ $(calc "$b == 0") -eq 1 ]] && fail "division by zero"; r=$(calc "$a / $b") ;;
            pow) [[ "$b" =~ ^-?[0-9]+$ ]] || fail "pow needs an integer exponent"; r=$(calc "$a ^ $b") ;;
            mod) [[ "$a" =~ ^-?[0-9]+$ && "$b" =~ ^-?[0-9]+$ ]] || fail "mod needs integers"
                 [[ "$b" -eq 0 ]] && fail "division by zero"; r=$(( a % b )) ;;
        esac ;;
    sqrt|sin|cos|tan|ln|exp|abs|fact)
        [[ $# -eq 2 ]] || usage
        case "$op" in
            sqrt) [[ $(calc "$a < 0") -eq 1 ]] && fail "sqrt of a negative number"; r=$(calc "sqrt($a)") ;;
            sin) r=$(calc "s($a * 4 * a(1) / 180)") ;;
            cos) r=$(calc "c($a * 4 * a(1) / 180)") ;;
            tan) [[ $(calc "x = c($a * 4 * a(1) / 180); if (x < 0) x = -x; x < 0.000001") -eq 1 ]] && fail "tan undefined"
                 r=$(calc "s($a * 4 * a(1) / 180) / c($a * 4 * a(1) / 180)") ;;
            ln) [[ $(calc "$a <= 0") -eq 1 ]] && fail "ln of a non-positive number"; r=$(calc "l($a)") ;;
            exp) r=$(calc "e($a)") ;;
            abs) r=${a#-} ;;
            fact) if ! [[ "$a" =~ ^[0-9]+$ ]] || (( a > 20 )); then fail "fact needs an integer 0..20"; fi
                  r=1; for (( i = 2; i <= a; i++ )); do r=$(( r * i )); done ;;
        esac ;;
    *) usage ;;
esac
# Normalise: integer ops stay integers; real results are rounded to 6 decimals; no "-0".
if [[ "$op" != mod && "$op" != fact ]]; then
    r=$(printf '%.6f' "$r")
    [[ "$r" == "-0.000000" ]] && r=0.000000
fi
echo "result=${r}"
