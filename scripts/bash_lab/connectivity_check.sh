#!/usr/bin/env bash
# SCR-16 TCP connectivity check. Usage: connectivity_check.sh HOST PORT [TIMEOUT_SECONDS(1-10)]
# HOST is restricted to localhost / 127.0.0.1 / ::1. Private lab addresses (10.x.x.x, 172.16-31.x.x)
# are accepted only inside the LinuxForge lab container (/lab exists), where they can only reach
# lab networks; on the host they could reach machines LinuxForge does not own, so they are refused.
# The public internet is never probed. Uses bash's /dev/tcp with a timeout.
# Prints: target=HOST:PORT, reachable=yes|no, elapsed_ms=N. Exit 0 if reachable, 1 if not, 2 on bad input.
set -euo pipefail

usage() { echo "usage: $0 HOST PORT [TIMEOUT 1-10]" >&2; exit 2; }
[[ $# -ge 2 && $# -le 3 ]] || usage
host=$1 port=$2 t=${3:-3}
if ! [[ "$port" =~ ^[0-9]{1,5}$ ]] || (( port < 1 || port > 65535 )); then usage; fi
[[ "$t" =~ ^([1-9]|10)$ ]] || usage
case "$host" in
    localhost|127.0.0.1|::1) ;;
    *)
        if [[ ! "$host" =~ ^(10\.[0-9]{1,3}|172\.(1[6-9]|2[0-9]|3[01]))\.[0-9]{1,3}\.[0-9]{1,3}$ ]]; then
            echo "refused: only loopback or private lab addresses are checked" >&2
            exit 2
        fi
        if [[ ! -d /lab ]]; then
            echo "refused: private lab addresses are only checked inside the lab container" >&2
            exit 2
        fi ;;
esac
start=$(date +%s%N)
# shellcheck disable=SC2016 # $1/$2 are expanded by the inner bash, not here
if timeout "$t" bash -c 'exec 3<>"/dev/tcp/$1/$2"' _ "$host" "$port" 2>/dev/null; then
    ok=yes
else
    ok=no
fi
echo "target=${host}:${port}"
echo "reachable=${ok}"
echo "elapsed_ms=$(( ($(date +%s%N) - start) / 1000000 ))"
[[ "$ok" == yes ]]
