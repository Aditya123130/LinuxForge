#!/usr/bin/env bash
# Build the exact-source archive for the independent reviewers (A11, A18):
#
#   bash scripts/review_archive.sh COMMIT OUT_DIR > docs/release/final/review_archive_manifest.txt
#
# The archive is `git archive --format=zip` of one commit. It therefore contains only tracked files:
# no .venv, dist, caches, lab state, keys, VM images or untracked files, and the git-ignored PDFs are
# left out. Its ZIP comment is the full commit hash, and the file times are the commit time. The script:
#   - builds the archive twice and compares the bytes;
#   - extracts it and compares every file with `git ls-tree` of the commit (blob hashes);
#   - scans the contents for private keys, cloud tokens and this host's identity;
#   - prints a redacted manifest.
# It writes only into OUT_DIR. No network, no push, no tag.
#
# After the manifest and docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md are committed, assemble the reviewer's handover kit
# (LF-REV-004: those two records name the archive's hash, so they cannot be inside it):
#
#   bash scripts/review_archive.sh --kit OUT_DIR
#
# copies both records next to the ZIP, refuses if either does not name the ZIP's actual SHA-256, and
# writes OUT_DIR/HANDOVER_SHA256SUMS over the four handover files.
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"
if [[ $# -eq 2 && $1 == --kit ]]; then
    kit=$2
    zips=("$kit"/LinuxForge_*_Independent_Review_Source.zip)
    [[ ${#zips[@]} -eq 1 && -f ${zips[0]} ]] || { echo "expected exactly one review ZIP in $kit" >&2; exit 2; }
    zip=$(basename "${zips[0]}")
    sha=$(sha256sum "$kit/$zip" | cut -d' ' -f1)
    for rec in docs/release/qualification/FINAL_RELEASE_ARTIFACTS.md docs/release/final/review_archive_manifest.txt; do
        grep -q "$sha" "$rec" || { echo "$rec does not name the archive SHA-256 $sha" >&2; exit 3; }
        cp "$rec" "$kit/"
    done
    (cd "$kit" && sha256sum "$zip" "$zip.sha256" FINAL_RELEASE_ARTIFACTS.md review_archive_manifest.txt > HANDOVER_SHA256SUMS)
    cat "$kit/HANDOVER_SHA256SUMS"
    exit 0
fi
if [[ $# -ne 2 ]]; then echo "usage: $0 COMMIT OUT_DIR | $0 --kit OUT_DIR" >&2; exit 2; fi
commit=$(git rev-parse --verify "$1^{commit}")
tree=$(git rev-parse "$commit^{tree}")
out=$(mkdir -p "$2" && cd "$2" && pwd)
ver=$(git show "$commit:src/linuxforge/__init__.py" | sed -n 's/^__version__ = "\(.*\)"/\1/p')
name="LinuxForge_${ver}_Independent_Review_Source.zip"
prefix="LinuxForge-${ver}/"
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT

git archive --format=zip --prefix="$prefix" -o "$work/a.zip" "$commit"
git archive --format=zip --prefix="$prefix" -o "$work/b.zip" "$commit"
if cmp -s "$work/a.zip" "$work/b.zip"; then same=yes; else same=no; fi
cp "$work/a.zip" "$out/$name"
sha=$(sha256sum "$out/$name" | cut -d' ' -f1)
sha256sum "$out/$name" | sed "s#  .*/#  #" > "$out/$name.sha256"

# extract and compare with the commit, file by file (git blob hashes)
mkdir "$work/x"; (cd "$work/x" && unzip -q "$out/$name")
mismatch=0; n=0
while IFS=$'\t' read -r meta path; do
    n=$((n + 1))
    want=$(cut -d' ' -f3 <<< "$meta"); mode=$(cut -d' ' -f1 <<< "$meta")
    f="$work/x/$prefix$path"
    if [[ $mode == 120000 ]]; then got=$(printf '%s' "$(readlink "$f")" | git hash-object --stdin)
    else got=$(git hash-object --no-filters "$f" 2>/dev/null || echo missing); fi
    [[ $got == "$want" ]] || { mismatch=$((mismatch + 1)); echo "MISMATCH $path" >&2; }
done < <(git ls-tree -r "$commit")
extra=$(( $(find "$work/x/$prefix" -type f -o -type l | wc -l) - n ))

# confidentiality scan of the extracted contents
# grep exits 1 when nothing matches; any other non-zero status is a scanner error and aborts the script
scan() { local rc=0; grep "$@" > "$work/scan" || rc=$?; ((rc <= 1)) || { echo "scan failed: grep $*" >&2; exit 4; }; wc -l < "$work/scan"; }
keys=$(scan -rIlE 'BEGIN (RSA |OPENSSH |EC |DSA )?PRIVATE KEY|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30}|xox[bp]-' "$work/x")
ident=$(scan -rIliE "\\b$(id -un)\\b|$(hostname)|$HOME" "$work/x")
banned=$(find "$work/x" \( -name .venv -o -name dist -o -name __pycache__ -o -name '*.qcow2' -o -name '*.img' \
    -o -name '*.iso' -o -name '*.pdf' -o -name '*.key' -o -name '*.pem' -o -name 'id_*' -o -name '*.sqlite' \) | wc -l)

echo "LinuxForge independent review source archive"
echo "built: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "archive: $name"
echo "sha256: $sha"
echo "size_bytes: $(stat -c %s "$out/$name")"
echo "version: $ver"
echo "commit: $commit"
echo "tree: $tree"
echo "zip comment (commit id): $(unzip -z "$out/$name" | tail -1)"
echo "files: $n tracked files; extracted files matching the commit's blobs: $((n - mismatch)); mismatches: $mismatch; extra: $extra"
echo "two archives of the same commit byte-identical: $same"
echo "scan: private keys or tokens: $keys files; this host's user name, host name or home path: $ident files; excluded kinds found (.venv, dist, caches, disk images, PDFs, key files, databases): $banned"
scan -rIlE 'github\.com/[A-Za-z0-9-]+/LinuxForge' "$work/x" > /dev/null
origin=$(sed "s#$work/x/$prefix##" "$work/scan" | sort | tr '\n' ' ')
echo "kept (owner decision): files naming the repository origin (the owner's GitHub account): ${origin:-none}"
echo "excluded by construction (not tracked): .venv/, dist/, build caches, lab state and generated secrets (~/.local/state/linuxforge), VM images (~/.local/share/linuxforge/vm), evidence of local runs (evidence/), the governing PDFs, untracked files"
echo
echo "contents by top-level directory (files):"
git ls-tree -r --name-only "$commit" | awk -F/ '{print (NF>1 ? $1"/" : $1)}' | sort | uniq -c | sort -rn
[[ $mismatch -eq 0 && $extra -eq 0 && $keys -eq 0 && $ident -eq 0 && $banned -eq 0 && $same == yes ]]
