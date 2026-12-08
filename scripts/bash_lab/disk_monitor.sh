#!/usr/bin/env bash
# SCR-15 Disk monitoring. Usage: disk_monitor.sh [PATH] [WARN_PERCENT(1-100)]
# Uses `df -P` for the filesystem holding PATH (default: current directory).
# Prints: filesystem_use_percent=, available_kb=, status=ok|warn. Exit 2 on bad input, 1 if PATH is missing.
set -euo pipefail

path=${1:-.} warn=${2:-90}
if ! [[ "$warn" =~ ^[0-9]{1,3}$ ]] || (( warn < 1 || warn > 100 )); then
    echo "usage: $0 [PATH] [WARN 1-100]" >&2
    exit 2
fi
[[ -e "$path" ]] || { echo "error: $path does not exist" >&2; exit 1; }
read -r avail pct < <(df -P -k -- "$path" | awk 'NR == 2 {gsub("%", "", $5); print $4, $5}')
echo "filesystem_use_percent=${pct}"
echo "available_kb=${avail}"
if (( pct >= warn )); then echo "status=warn"; else echo "status=ok"; fi
