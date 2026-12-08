#!/usr/bin/env bash
# SCR-17 Service health (read-only). Usage: service_health.sh UNIT [--user]
# Asks systemd whether UNIT is active and enabled; it never starts, stops or changes anything.
# UNIT may contain only letters, digits, '.', '-', '_' and '@'.
# Prints: unit=, active=STATE, enabled=STATE, healthy=yes|no. Exit 0 healthy, 1 not, 2 bad input,
# 3 if systemd is not available.
set -euo pipefail

[[ $# -ge 1 && $# -le 2 && "$1" =~ ^[A-Za-z0-9._@-]{1,64}$ ]] || { echo "usage: $0 UNIT [--user]" >&2; exit 2; }
unit=$1
scope=()
if [[ $# -eq 2 ]]; then
    [[ "$2" == "--user" ]] || { echo "usage: $0 UNIT [--user]" >&2; exit 2; }
    scope=(--user)
fi
command -v systemctl >/dev/null || { echo "error: systemctl not available" >&2; exit 3; }
active=$(systemctl "${scope[@]}" is-active -- "$unit" 2>/dev/null || true)
enabled=$(systemctl "${scope[@]}" is-enabled -- "$unit" 2>/dev/null || true)
echo "unit=${unit}"
echo "active=${active:-unknown}"
echo "enabled=${enabled:-unknown}"
if [[ "$active" == active ]]; then echo "healthy=yes"; else echo "healthy=no"; exit 1; fi
