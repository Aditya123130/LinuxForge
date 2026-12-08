#!/usr/bin/env bash
# SCR-24 Package report (read-only). Usage: package_report.sh [PACKAGE...]
# Detects the package manager (dpkg, rpm or apk), counts installed packages and reports the
# version of each named package (default: bash coreutils). Package names: [a-z0-9.+-] only.
# Prints: manager=, installed=N, and version_<name>=VERSION|missing. Exit 2 on bad input, 3 if no manager.
set -euo pipefail

pkgs=("$@")
[[ ${#pkgs[@]} -gt 0 ]] || pkgs=(bash coreutils)
for p in "${pkgs[@]}"; do [[ "$p" =~ ^[a-z0-9][a-z0-9.+-]{0,40}$ ]] || { echo "invalid package name: $p" >&2; exit 2; }; done
if command -v dpkg-query >/dev/null; then
    manager=dpkg
    count=$(dpkg-query -W -f '${db:Status-Abbrev}\n' | grep -c '^ii' || true)
    ver() { dpkg-query -W -f '${Version}' "$1" 2>/dev/null || echo missing; }
elif command -v rpm >/dev/null; then
    manager=rpm
    count=$(rpm -qa | wc -l)
    ver() { rpm -q --qf '%{VERSION}-%{RELEASE}' "$1" 2>/dev/null || echo missing; }
elif command -v apk >/dev/null; then
    manager=apk
    count=$(apk info 2>/dev/null | wc -l)
    ver() { local v; v=$(apk info -e -v "$1" 2>/dev/null) && echo "${v#"$1"-}" || echo missing; }
else
    echo "error: no supported package manager" >&2
    exit 3
fi
echo "manager=${manager}"
echo "installed=${count}"
for p in "${pkgs[@]}"; do echo "version_${p//[.+-]/_}=$(ver "$p")"; done
