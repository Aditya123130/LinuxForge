#!/usr/bin/env bash
# SCR-13 CPU monitoring. Usage: cpu_monitor.sh [INTERVAL_SECONDS(1-5)] [WARN_PERCENT(1-100)]
# Samples /proc/stat twice and prints the busy percentage over the interval.
# Prints: cpu_busy_percent=N, cores=N, status=ok|warn. Exit 2 on bad input.
set -euo pipefail

interval=${1:-1} warn=${2:-90}
if ! [[ "$interval" =~ ^[1-5]$ && "$warn" =~ ^[0-9]{1,3}$ ]] || (( warn < 1 || warn > 100 )); then
    echo "usage: $0 [INTERVAL 1-5] [WARN 1-100]" >&2
    exit 2
fi

sample() { awk '/^cpu /{idle = $5 + $6; total = 0; for (i = 2; i <= NF; i++) total += $i; print total, idle}' /proc/stat; }
read -r t1 i1 < <(sample)
sleep "$interval"
read -r t2 i2 < <(sample)
dt=$(( t2 - t1 )) di=$(( i2 - i1 ))
busy=0
(( dt > 0 )) && busy=$(( (100 * (dt - di)) / dt ))
echo "cpu_busy_percent=${busy}"
echo "cores=$(grep -c '^processor' /proc/cpuinfo)"
if (( busy >= warn )); then echo "status=warn"; else echo "status=ok"; fi
