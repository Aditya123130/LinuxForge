#!/usr/bin/env bash
# SCR-18 Permission check. Usage: permission_check.sh PATH [PATH...]
# For each path prints "PATH MODE SYMBOLIC" and flags risky permissions: world-writable entries
# (without the sticky bit for directories) and setuid/setgid files.
# Prints summary lines checked=, world_writable=, setid=. Exit 1 if any risky entry was found,
# 2 on bad input or a missing path.
set -euo pipefail

[[ $# -ge 1 ]] || { echo "usage: $0 PATH [PATH...]" >&2; exit 2; }
checked=0 ww=0 setid=0
for p in "$@"; do
    [[ -e "$p" || -L "$p" ]] || { echo "error: $p does not exist" >&2; exit 2; }
    mode=$(stat -c %a -- "$p")
    sym=$(stat -c %A -- "$p")
    flag=""
    m=$((8#$mode))
    if (( m & 8#0002 )) && ! [[ -d "$p" && $(( m & 8#1000 )) -ne 0 ]] && [[ ! -L "$p" ]]; then
        flag+=" WORLD-WRITABLE"; ww=$((ww + 1))
    fi
    if (( m & 8#6000 )); then
        flag+=" SETID"; setid=$((setid + 1))
    fi
    echo "${p} ${mode} ${sym}${flag}"
    checked=$((checked + 1))
done
echo "checked=${checked}"
echo "world_writable=${ww}"
echo "setid=${setid}"
(( ww == 0 && setid == 0 ))
