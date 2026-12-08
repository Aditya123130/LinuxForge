#!/usr/bin/env bash
# SCR-02 Create a test user with a password (syllabus LAB10-b).
# DISPOSABLE ENVIRONMENTS ONLY: refuses to run unless /lab exists (the LinuxForge lab container)
# and the user name starts with "lf". Usage: user_create.sh USER
# The password is random, set through chpasswd's stdin, and never printed.
# Prints: created=USER, uid=N, home_exists=yes|no, password_status=P. Exit 2 on bad input.
set -euo pipefail

usage() { echo "usage: user_create.sh USER   (USER must match ^lf[a-z0-9_]{1,14}\$)" >&2; exit 2; }
[[ $# -eq 1 ]] || usage
user=$1
[[ "$user" =~ ^lf[a-z0-9_]{1,14}$ ]] || usage
if [[ ! -d /lab || $(id -u) -ne 0 ]]; then
    echo "refused: account scripts run only as root inside the LinuxForge lab container" >&2
    exit 3
fi
if getent passwd "$user" >/dev/null; then
    echo "error: user $user already exists" >&2
    exit 1
fi
useradd --create-home --shell /bin/bash "$user"
password=$(head -c 18 /dev/urandom | base64 | tr -d '/+=\n')
printf '%s:%s\n' "$user" "$password" | chpasswd
unset password
home=$(getent passwd "$user" | cut -d: -f6)
echo "created=${user}"
echo "uid=$(id -u "$user")"
if [[ -d "$home" ]]; then echo "home_exists=yes"; else echo "home_exists=no"; fi
echo "password_status=$(passwd --status "$user" | awk '{print $2}')"
