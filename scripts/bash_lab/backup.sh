#!/usr/bin/env bash
# SCR-20 Backup. Usage: backup.sh SOURCE_DIR ARCHIVE.tar.gz
# Creates a gzip-compressed tar archive of SOURCE_DIR (relative path, no '..') and a SHA-256
# sidecar file ARCHIVE.tar.gz.sha256. Refuses to overwrite an existing archive.
# Prints: archive=, members=N, sha256=HEX. Exit 2 on bad input, 1 on failure.
set -euo pipefail

usage() { echo "usage: $0 SOURCE_DIR ARCHIVE.tar.gz" >&2; exit 2; }
[[ $# -eq 2 ]] || usage
src=$1 archive=$2
for p in "$src" "$archive"; do case "$p" in /*|*..*|"") usage ;; esac; done
[[ "$archive" == *.tar.gz ]] || usage
[[ -d "$src" && ! -L "$src" ]] || { echo "error: $src is not a directory" >&2; exit 2; }
[[ ! -e "$archive" ]] || { echo "error: $archive already exists" >&2; exit 2; }
tar --create --gzip --file "$archive" -- "$src"
sha256sum -- "$archive" > "${archive}.sha256"
members=$(tar --list --gzip --file "$archive" | wc -l)
digest=$(cut -d' ' -f1 -- "${archive}.sha256")  # "--": an ARCHIVE starting with '-' is never an option
[[ "$digest" =~ ^[0-9a-f]{64}$ ]] || { echo "error: could not record the archive checksum" >&2; exit 1; }
echo "archive=${archive}"
echo "members=${members}"
echo "sha256=${digest}"
