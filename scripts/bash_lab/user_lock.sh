#!/usr/bin/env bash
# SCR-04 Lock, unlock or show the status of a test account.
# DISPOSABLE ENVIRONMENTS ONLY (see user_create.sh). Usage: user_lock.sh lock|unlock|status USER
# Prints: user=, action=, status=L|P|NP (L = locked). Exit 2 on bad input, 1 if no such user.
set -euo pipefail

usage() { echo "usage: user_lock.sh lock|unlock|status USER" >&2; exit 2; }
[[ $# -eq 2 ]] || usage
action=$1 user=$2
[[ "$user" =~ ^lf[a-z0-9_]{1,14}$ ]] || usage
case "$action" in lock|unlock|status) ;; *) usage ;; esac
if [[ ! -d /lab || $(id -u) -ne 0 ]]; then
    echo "refused: account scripts run only as root inside the LinuxForge lab container" >&2
    exit 3
fi
getent passwd "$user" >/dev/null || { echo "error: no such user $user" >&2; exit 1; }
case "$action" in
    lock) usermod --lock "$user" ;;
    unlock) usermod --unlock "$user" ;;
    status) ;;
esac
echo "user=${user}"
echo "action=${action}"
echo "status=$(passwd --status "$user" | awk '{print $2}')"
