#!/usr/bin/env bash
# Regression tests for docs/phase0/env_probe.sh SELinux detection (defect PH0-DEF-001).
# Uses synthetic fixtures in a temporary directory; touches nothing outside it.
# Usage: bash docs/phase0/test_env_probe.sh    (exit 0 = all pass)
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=env_probe.sh
source "$HERE/env_probe.sh"

T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
pass=0; fail=0

expect() { # expect <case> <output> <fact> <value>
  if grep -qx "selinux_$3: $4" <<<"$2"; then pass=$((pass+1)); printf 'PASS  %-38s %s=%s\n' "$1" "$3" "$4"
  else fail=$((fail+1)); printf 'FAIL  %-38s expected %s=%s, got: %s\n' "$1" "$3" "$4" "$(grep "selinux_$3" <<<"$2")"; fi
}
reject() { # reject <case> <output> <pattern>
  if grep -q "$3" <<<"$2"; then fail=$((fail+1)); printf 'FAIL  %-38s output must not contain "%s"\n' "$1" "$3"
  else pass=$((pass+1)); printf 'PASS  %-38s does not contain "%s"\n' "$1" "$3"; fi
}
run() { PROBE_SELINUXFS="$1" PROBE_MOUNTS="$2" PROBE_KCONFIG="$3" PROBE_LSM="$4" selinux_report; }

printf 'CONFIG_SECURITY_SELINUX=y\n' >"$T/kconfig_y"
printf '# CONFIG_SECURITY_SELINUX is not set\nCONFIG_X=y\n' >"$T/kconfig_n"
printf 'none / ext4 rw 0 0\n' >"$T/mounts_none"
printf 'lockdown,capability,landlock,yama,apparmor\n' >"$T/lsm_apparmor"
printf 'lockdown,capability,selinux\n' >"$T/lsm_selinux"

# Case 1 - THE REGRESSION (WSL2 reality): empty directory exists, nothing mounted.
mkdir -p "$T/c1/selinux"
out=$(run "$T/c1/selinux" "$T/mounts_none" "$T/kconfig_y" "$T/absent_lsm")
expect "c1 empty-dir-not-mounted" "$out" kernel_support yes
expect "c1 empty-dir-not-mounted" "$out" fs_directory present-empty
expect "c1 empty-dir-not-mounted" "$out" fs_mounted no
expect "c1 empty-dir-not-mounted" "$out" status disabled
expect "c1 empty-dir-not-mounted" "$out" mode not-applicable
expect "c1 empty-dir-not-mounted" "$out" lsm_active unknown
reject "c1 empty-dir-not-mounted" "$out" "fs_mounted: yes"
reject "c1 empty-dir-not-mounted" "$out" "selinuxfs mounted"

# Case 2 - mounted and enforcing.
mkdir -p "$T/c2/selinux"; echo 1 >"$T/c2/selinux/enforce"
printf 'selinuxfs %s selinuxfs rw 0 0\n' "$T/c2/selinux" >"$T/mounts_c2"
out=$(run "$T/c2/selinux" "$T/mounts_c2" "$T/kconfig_y" "$T/lsm_selinux")
expect "c2 mounted-enforcing" "$out" fs_mounted yes
expect "c2 mounted-enforcing" "$out" status enabled
expect "c2 mounted-enforcing" "$out" mode enforcing
expect "c2 mounted-enforcing" "$out" lsm_active yes

# Case 3 - mounted and permissive.
mkdir -p "$T/c3/selinux"; echo 0 >"$T/c3/selinux/enforce"
printf 'selinuxfs %s selinuxfs rw 0 0\n' "$T/c3/selinux" >"$T/mounts_c3"
out=$(run "$T/c3/selinux" "$T/mounts_c3" "$T/kconfig_y" "$T/lsm_selinux")
expect "c3 mounted-permissive" "$out" mode permissive

# Case 4 - mounted but enforce file unreadable/missing: mode must be unknown, not guessed.
mkdir -p "$T/c4/selinux"; touch "$T/c4/selinux/other"
printf 'selinuxfs %s selinuxfs rw 0 0\n' "$T/c4/selinux" >"$T/mounts_c4"
out=$(run "$T/c4/selinux" "$T/mounts_c4" "$T/kconfig_y" "$T/lsm_selinux")
expect "c4 mounted-mode-unreadable" "$out" status enabled
expect "c4 mounted-mode-unreadable" "$out" mode unknown

# Case 5 - populated directory but a different filesystem type mounted there: not selinuxfs.
mkdir -p "$T/c5/selinux"; echo 1 >"$T/c5/selinux/enforce"
printf 'tmpfs %s tmpfs rw 0 0\n' "$T/c5/selinux" >"$T/mounts_c5"
out=$(run "$T/c5/selinux" "$T/mounts_c5" "$T/kconfig_y" "$T/lsm_apparmor")
expect "c5 wrong-fstype" "$out" fs_directory present-populated
expect "c5 wrong-fstype" "$out" fs_mounted no
expect "c5 wrong-fstype" "$out" lsm_active no

# Case 6 - no evidence at all: everything unknown/absent, never "yes".
out=$(run "$T/c6/none" "$T/absent_mounts" "$T/absent_kconfig" "$T/absent_lsm")
expect "c6 no-evidence" "$out" kernel_support unknown
expect "c6 no-evidence" "$out" fs_directory absent
expect "c6 no-evidence" "$out" fs_mounted unknown
expect "c6 no-evidence" "$out" status unknown
expect "c6 no-evidence" "$out" mode unknown

# Case 7 - kernel built without SELinux.
out=$(run "$T/c7/none" "$T/mounts_none" "$T/kconfig_n" "$T/lsm_apparmor")
expect "c7 kernel-without-selinux" "$out" kernel_support no

printf '\n%d passed, %d failed\n' "$pass" "$fail"
[[ $fail -eq 0 ]]
