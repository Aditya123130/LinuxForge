#!/usr/bin/env bash
# SCR-14 Memory monitoring. Usage: mem_monitor.sh [WARN_PERCENT(1-100)]
# Reads MemTotal and MemAvailable from /proc/meminfo.
# Prints: mem_total_kb=, mem_available_kb=, mem_used_percent=, status=ok|warn. Exit 2 on bad input.
set -euo pipefail

warn=${1:-90}
if ! [[ "$warn" =~ ^[0-9]{1,3}$ ]] || (( warn < 1 || warn > 100 )); then
    echo "usage: $0 [WARN 1-100]" >&2
    exit 2
fi
total=$(awk '/^MemTotal:/{print $2}' /proc/meminfo)
avail=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
[[ -n "$total" && -n "$avail" ]] || { echo "error: /proc/meminfo incomplete" >&2; exit 1; }
used=$(( (100 * (total - avail)) / total ))
echo "mem_total_kb=${total}"
echo "mem_available_kb=${avail}"
echo "mem_used_percent=${used}"
if (( used >= warn )); then echo "status=warn"; else echo "status=ok"; fi
