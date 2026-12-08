#!/usr/bin/env bash
# SCR-22 System health report (read-only). Usage: health_report.sh
# Collects kernel, uptime, load, memory and root-filesystem usage into key=value lines and an
# overall status (warn if memory or disk use >= 90%, or 1-minute load > 2 x CPU count).
set -euo pipefail
[[ $# -eq 0 ]] || { echo "usage: health_report.sh   (takes no arguments)" >&2; exit 2; }

cores=$(grep -c '^processor' /proc/cpuinfo)
read -r load1 _ < /proc/loadavg
up=$(cut -d' ' -f1 /proc/uptime)
total=$(awk '/^MemTotal:/{print $2}' /proc/meminfo)
avail=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
mem=$(( (100 * (total - avail)) / total ))
disk=$(df -P / | awk 'NR == 2 {gsub("%", "", $5); print $5}')
echo "kernel=$(uname -r)"
echo "uptime_seconds=${up%.*}"
echo "cores=${cores}"
echo "load1=${load1}"
echo "mem_used_percent=${mem}"
echo "root_used_percent=${disk}"
status=ok
(( mem >= 90 || disk >= 90 )) && status=warn
awk -v l="$load1" -v c="$cores" 'BEGIN { exit !(l > 2 * c) }' && status=warn
echo "status=${status}"
