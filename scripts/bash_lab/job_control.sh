#!/usr/bin/env bash
# Job control demonstration used by EXP-017 (SYS-009): background jobs, `jobs`, stopping with
# SIGSTOP, continuing in the background with `bg`, waiting in the foreground with `fg`, and kill.
# Usage: job_control.sh
set -euo pipefail
[[ $# -eq 0 ]] || { echo "usage: job_control.sh   (takes no arguments)" >&2; exit 2; }
set -m  # job control in a non-interactive shell

state() { cut -d' ' -f3 "/proc/$1/stat"; }

sleep 30 &
j1=$!
sleep 1 &
j2=$!
echo "jobs_started=$(jobs -p | wc -l)"
kill -STOP "$j1"
sleep 0.2
echo "job1_state_after_stop=$(state "$j1")"
echo "jobs_stopped=$(jobs -s | wc -l)"
bg %1 >/dev/null
sleep 0.2
echo "job1_state_after_bg=$(state "$j1")"
fg %2 >/dev/null   # waits in the foreground until the short job finishes
echo "job2_fg_status=$?"
if kill -0 "$j2" 2>/dev/null; then echo "job2_finished=no"; else echo "job2_finished=yes"; fi
kill %1
wait "$j1" 2>/dev/null || echo "job1_exit=$?"
echo "jobs_left=$(jobs -p | wc -l)"
