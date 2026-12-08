#!/usr/bin/env bash
# SCR-01 Logged-in users (syllabus LAB10-a).
# Usage: logged_in_users.sh            -> session and user counts from `who`
# Prints: sessions=N, distinct_users=N, me_logged_in=yes|no. Exit 0, or 1 if `who` fails.
# Concepts: command substitution, pipes, sort -u, wc, if/else.
set -euo pipefail
[[ $# -eq 0 ]] || { echo "usage: logged_in_users.sh   (takes no arguments)" >&2; exit 2; }

if ! listing=$(who 2>/dev/null); then
    echo "error: who failed" >&2
    exit 1
fi
sessions=0
users=0
if [[ -n "$listing" ]]; then
    sessions=$(printf '%s\n' "$listing" | wc -l)
    users=$(printf '%s\n' "$listing" | awk '{print $1}' | sort -u | wc -l)
fi
me=$(id -un)
if printf '%s\n' "$listing" | awk '{print $1}' | grep -qxF -- "$me"; then
    logged=yes
else
    logged=no
fi
echo "sessions=${sessions}"
echo "distinct_users=${users}"
echo "me_logged_in=${logged}"
