#!/usr/bin/env bash
# SCR-23 Cron demonstration (syllabus LAB03-f).
# DISPOSABLE ENVIRONMENTS ONLY: refuses to run unless it is root inside the LinuxForge lab container
# (/lab exists); the host crontab is never touched. Usage: cron_demo.sh [WAIT_SECONDS(65-130)]
# Installs a per-minute job for a lab user, starts busybox crond, waits until the job has run,
# then removes the crontab and stops crond. Prints: runs=N, crontab_removed=yes, crond_stopped=yes.
set -euo pipefail

wait_s=${1:-75}
if ! [[ "$wait_s" =~ ^[0-9]{2,3}$ ]] || (( wait_s < 65 || wait_s > 130 )); then
    echo "usage: cron_demo.sh [WAIT 65-130]" >&2
    exit 2
fi
if [[ ! -d /lab || $(id -u) -ne 0 ]]; then
    echo "refused: cron demo runs only as root inside the LinuxForge lab container" >&2
    exit 3
fi
user=lfcron
getent passwd "$user" >/dev/null || useradd --create-home --shell /bin/sh "$user"
out=/lab/cron_ticks.log
install -o "$user" -m 0644 /dev/null "$out"
# minute hour day-of-month month day-of-week command
echo "* * * * * date -u +%Y-%m-%dT%H:%M:%SZ >> $out" | crontab -u "$user" -
echo "installed: $(crontab -u "$user" -l)"
crond -b -l 8 -L /lab/crond.log
deadline=$((SECONDS + wait_s))
while (( SECONDS < deadline )) && [[ ! -s "$out" ]]; do sleep 2; done
runs=$(wc -l < "$out")
crontab -u "$user" -r
if crontab -u "$user" -l >/dev/null 2>&1; then echo "crontab_removed=no"; else echo "crontab_removed=yes"; fi
pkill -x crond || true
sleep 1
if pgrep -x crond >/dev/null; then echo "crond_stopped=no"; else echo "crond_stopped=yes"; fi
echo "runs=${runs}"
(( runs >= 1 ))
