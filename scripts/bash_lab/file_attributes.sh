#!/usr/bin/env bash
# SCR-07 File attributes (syllabus LAB10-e). Usage: file_attributes.sh PATH
# Prints type, size, octal and symbolic permissions, link count, whether the caller owns it and
# whether it is readable/writable/executable for the caller. Never follows a symlink argument.
# Exit 2 on bad input, 1 if PATH does not exist.
set -euo pipefail

[[ $# -eq 1 && -n "$1" ]] || { echo "usage: $0 PATH" >&2; exit 2; }
p=$1
if [[ ! -e "$p" && ! -L "$p" ]]; then
    echo "error: $p does not exist" >&2
    exit 1
fi
if [[ -L "$p" ]]; then type=symlink
elif [[ -d "$p" ]]; then type=directory
elif [[ -f "$p" ]]; then type=regular
else type=other
fi
echo "type=${type}"
echo "size=$(stat -c %s -- "$p")"
echo "octal=$(stat -c %a -- "$p")"
echo "symbolic=$(stat -c %A -- "$p")"
echo "links=$(stat -c %h -- "$p")"
if [[ $(stat -c %u -- "$p") -eq $(id -u) ]]; then echo "owned_by_me=yes"; else echo "owned_by_me=no"; fi
if [[ -r "$p" ]]; then echo "can_r=yes"; else echo "can_r=no"; fi
if [[ -w "$p" ]]; then echo "can_w=yes"; else echo "can_w=no"; fi
if [[ -x "$p" ]]; then echo "can_x=yes"; else echo "can_x=no"; fi
