#!/usr/bin/env bash
# SCR-21 Restore. Usage: restore.sh ARCHIVE.tar.gz DEST_DIR
# Verifies ARCHIVE against its .sha256 sidecar, refuses archives with absolute paths, '..' members,
# links or device files, then extracts into DEST_DIR (created; must not exist) without restoring
# ownership. Prints: verified=yes, restored=N. Exit 1 if verification fails, 2 on bad input.
set -euo pipefail

usage() { echo "usage: $0 ARCHIVE.tar.gz DEST_DIR" >&2; exit 2; }
[[ $# -eq 2 ]] || usage
archive=$1 dest=$2
for p in "$archive" "$dest"; do case "$p" in /*|*..*|"") usage ;; esac; done
[[ -f "$archive" && -f "${archive}.sha256" ]] || { echo "error: archive or checksum missing" >&2; exit 2; }
[[ ! -e "$dest" ]] || { echo "error: $dest already exists" >&2; exit 2; }
if ! sha256sum --check --status -- "${archive}.sha256"; then
    echo "verified=no"
    echo "error: checksum mismatch, nothing restored" >&2
    exit 1
fi
# Types come from the verbose listing (first character only); names from the plain listing, one full
# name per line (tar escapes newlines in names), so a name with spaces cannot hide a '..' component.
while IFS= read -r line; do
    type=${line:0:1}
    case "$type" in -|d) ;; *) echo "error: unsafe member type '$type'" >&2; exit 1 ;; esac
done < <(tar --list --verbose --gzip --file "$archive")
while IFS= read -r name; do
    case "$name" in
        /*|*..*|*\\*) echo "error: unsafe member path $name" >&2; exit 1 ;;  # also escaped (non-printable) names
    esac
done < <(tar --list --gzip --file "$archive")
mkdir -- "$dest"
tar --extract --gzip --file "$archive" --directory "$dest" --no-same-owner --no-same-permissions
echo "verified=yes"
echo "restored=$(find "./$dest" -mindepth 1 | wc -l)"  # ./: a DEST starting with - is never a find predicate
