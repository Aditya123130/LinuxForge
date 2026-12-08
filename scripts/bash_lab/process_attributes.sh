#!/usr/bin/env bash
# SCR-08 Process attributes (syllabus LAB10-e,f). Usage: process_attributes.sh
# Starts a background `sleep`, then reports attributes of this shell and of that child from
# /proc/<pid>/stat: PID, PPID, state, nice value and command name, and terminates the child.
# Prints key=value lines. Exit 1 if /proc is unavailable.
set -euo pipefail
[[ $# -eq 0 ]] || { echo "usage: process_attributes.sh   (takes no arguments)" >&2; exit 2; }

[[ -r /proc/self/stat ]] || { echo "error: /proc not available" >&2; exit 1; }

field() { # field PID N  -> Nth field of /proc/PID/stat after the command name
    local rest
    rest=$(sed 's/^.*) //' "/proc/$1/stat")
    awk -v n="$2" '{print $n}' <<<"$rest"
}

sleep 30 &
child=$!
trap 'kill "$child" 2>/dev/null || true' EXIT
echo "shell_pid=$$"
echo "shell_ppid=$(field $$ 2)"
echo "child_pid=${child}"
echo "child_ppid=$(field "$child" 2)"
echo "child_state=$(field "$child" 1)"
echo "child_nice=$(field "$child" 17)"
echo "child_comm=$(cat "/proc/$child/comm")"
if [[ $(field "$child" 2) -eq $$ ]]; then echo "child_of_shell=yes"; else echo "child_of_shell=no"; fi
kill "$child"
wait "$child" 2>/dev/null || true
trap - EXIT
if kill -0 "$child" 2>/dev/null; then echo "child_terminated=no"; else echo "child_terminated=yes"; fi
