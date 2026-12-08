#!/usr/bin/env bash
# SCR-03 Modify a test user: add to a supplementary group and change the login shell.
# DISPOSABLE ENVIRONMENTS ONLY (see user_create.sh). Usage: user_modify.sh USER GROUP SHELL
# SHELL must be one of /bin/bash, /bin/sh, /sbin/nologin. Creates GROUP if it does not exist.
# Prints: user=, groups=a,b, shell=. Exit 2 on bad input, 1 if the user does not exist.
set -euo pipefail

usage() { echo "usage: user_modify.sh USER GROUP SHELL" >&2; exit 2; }
[[ $# -eq 3 ]] || usage
user=$1 group=$2 shell=$3
[[ "$user" =~ ^lf[a-z0-9_]{1,14}$ && "$group" =~ ^lf[a-z0-9_]{1,14}$ ]] || usage
case "$shell" in
    /bin/bash|/bin/sh|/sbin/nologin) ;;
    *) usage ;;
esac
if [[ ! -d /lab || $(id -u) -ne 0 ]]; then
    echo "refused: account scripts run only as root inside the LinuxForge lab container" >&2
    exit 3
fi
getent passwd "$user" >/dev/null || { echo "error: no such user $user" >&2; exit 1; }
getent group "$group" >/dev/null || groupadd "$group"
usermod --append --groups "$group" --shell "$shell" "$user"
echo "user=${user}"
echo "groups=$(id -nG "$user" | tr ' ' '\n' | sort | paste -sd, -)"
echo "shell=$(getent passwd "$user" | cut -d: -f7)"
