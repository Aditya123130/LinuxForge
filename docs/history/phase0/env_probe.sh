#!/usr/bin/env bash
# LinuxForge Phase 0 environment probe. READ-ONLY: no installs, no sudo, no host changes.
# Usage: bash docs/phase0/env_probe.sh > docs/phase0/environment_probe_corrected.txt
# Hostname and username are redacted for publication safety.
#
# Revision 2 (2026-12-06): fixed SELinux detection defect PH0-DEF-001.
#   Revision 1 reported "selinuxfs mounted" whenever the directory /sys/fs/selinux
#   existed. On WSL2 that directory exists but is empty and nothing is mounted on it.
#   SELinux state is now reported as six separate facts (see selinux_report).
#   Regression test: docs/phase0/test_env_probe.sh
#
# The script can be sourced (functions only) for testing. Test overrides:
#   PROBE_SELINUXFS  path of the selinuxfs mount point     (default /sys/fs/selinux)
#   PROBE_MOUNTS     mount table file                      (default /proc/self/mounts)
#   PROBE_KCONFIG    kernel config file, .gz or plain text (default /proc/config.gz)
#   PROBE_LSM        active LSM list file                  (default /sys/kernel/security/lsm)
set -u

# --- SELinux detection -------------------------------------------------------
# Prints six "selinux_<fact>: <value>" lines. Values are restricted to the
# vocabulary documented next to each fact; "unknown" means the fact could not
# be established from the evidence available to an unprivileged user.
selinux_report() {
  local fs="${PROBE_SELINUXFS:-/sys/fs/selinux}"
  local mounts="${PROBE_MOUNTS:-/proc/self/mounts}"
  local kconfig="${PROBE_KCONFIG:-/proc/config.gz}"
  local lsm="${PROBE_LSM:-/sys/kernel/security/lsm}"
  local kernel="unknown" lsm_active="unknown" fsdir="absent" mounted="unknown" enabled="unknown" mode="unknown"

  # 1. Kernel support: compile-time option (yes | no | unknown)
  if [[ -r "$kconfig" ]]; then
    local cfg
    if [[ "$kconfig" == *.gz ]]; then cfg=$(zcat "$kconfig" 2>/dev/null); else cfg=$(cat "$kconfig" 2>/dev/null); fi
    if grep -q '^CONFIG_SECURITY_SELINUX=y' <<<"$cfg"; then kernel="yes"
    elif [[ -n "$cfg" ]]; then kernel="no"; fi
  fi

  # 2. Runtime LSM list (yes | no | unknown). securityfs is often not mounted on WSL2.
  if [[ -r "$lsm" ]]; then
    if tr ',' '\n' <"$lsm" | grep -qx selinux; then lsm_active="yes"; else lsm_active="no"; fi
  fi

  # 3. Filesystem mount-point directory (present-empty | present-populated | absent)
  if [[ -d "$fs" ]]; then
    if [[ -n "$(ls -A "$fs" 2>/dev/null)" ]]; then fsdir="present-populated"; else fsdir="present-empty"; fi
  fi

  # 4. Actual mount status from the mount table (yes | no | unknown). Directory existence is NOT evidence.
  if [[ -r "$mounts" ]]; then
    if awk -v mp="$fs" '$2 == mp && $3 == "selinuxfs" {found=1} END {exit !found}' "$mounts"; then
      mounted="yes"
    else
      mounted="no"
    fi
  fi

  # 5 + 6. Enabled state and mode (enabled | disabled | unknown; enforcing | permissive | not-applicable | unknown)
  if [[ "$mounted" == "yes" ]]; then
    enabled="enabled"
    if [[ -r "$fs/enforce" ]]; then
      case "$(cat "$fs/enforce" 2>/dev/null)" in
        1) mode="enforcing" ;;
        0) mode="permissive" ;;
        *) mode="unknown" ;;
      esac
    fi
  elif [[ "$mounted" == "no" ]]; then
    # Without selinuxfs no policy can be loaded or queried, so SELinux is not active.
    enabled="disabled"; mode="not-applicable"
  fi

  printf 'selinux_kernel_support: %s\n' "$kernel"
  printf 'selinux_lsm_active: %s\n' "$lsm_active"
  printf 'selinux_fs_directory: %s\n' "$fsdir"
  printf 'selinux_fs_mounted: %s\n' "$mounted"
  printf 'selinux_status: %s\n' "$enabled"
  printf 'selinux_mode: %s\n' "$mode"
}

# --- Publication redaction ------------------------------------------------------
# Removes hostname, username, the host's own IPv4 addresses and MAC-derived IPv6
# link-local addresses. Subnets/routes are kept (needed for lab collision checks).
redact() {
  local H U ips expr
  H=$(hostname); U=$(id -un)
  expr=(-e "s/${H}/<host>/g" -e "s/\b${U}\b/<user>/g" -e 's/fe80::[0-9a-f:]*/fe80::<redacted>/g')
  for ips in $(hostname -I 2>/dev/null); do
    [[ "$ips" == *:* || "$ips" == 127.* ]] && continue
    expr+=(-e "s/\b${ips//./\\.}\b/<host-ipv4>/g")
  done
  sed "${expr[@]}"
}
sec() { printf '\n### %s\n' "$1"; }

main() {
  {
  sec "probe_revision"; echo "2 (SELinux detection corrected; see header)"
  sec "probe_time_utc"; date -u +%Y-%m-%dT%H:%M:%SZ
  sec "os-release"; cat /etc/os-release
  sec "kernel"; uname -srmo; cat /proc/version
  sec "wsl_conf"; cat /etc/wsl.conf 2>/dev/null || echo "none"
  sec "cpu"; nproc; lscpu | grep -E 'Model name|Virtualization|Hypervisor vendor|Virtualization type'
  sec "memory"; free -h
  sec "storage"; df -hT / /mnt/c 2>/dev/null; lsblk -o NAME,SIZE,RO,TYPE,MOUNTPOINTS
  sec "identity"; id; sudo -n true 2>/dev/null && echo "sudo: passwordless" || echo "sudo: password required (non-interactive sudo unavailable)"
  sec "init"; ps -p 1 -o comm=; systemctl is-system-running 2>&1; systemctl --version | head -1; systemctl --failed --no-legend 2>&1
  sec "cgroups"; stat -fc %T /sys/fs/cgroup; echo "controllers: $(cat /sys/fs/cgroup/cgroup.controllers)"
  sec "namespaces"; unshare --user --map-root-user --net true 2>/dev/null && echo "unprivileged user+net namespace: OK" || echo "unprivileged user+net namespace: FAIL"
  sec "kvm"; ls -l /dev/kvm 2>&1; { test -r /dev/kvm && test -w /dev/kvm; } && echo "kvm accessible to current user: yes" || echo "kvm accessible to current user: no"
  echo "kvm_amd nested: $(cat /sys/module/kvm_amd/parameters/nested 2>/dev/null || echo unknown)"
  sec "selinux"; selinux_report
  sec "kernel_config"; zcat /proc/config.gz 2>/dev/null | grep -E '^CONFIG_(KVM|KVM_AMD|BLK_DEV_LOOP|DM_CRYPT|MD_RAID1|BLK_DEV_DM|BRIDGE|NET_SCH_NETEM|VETH|SECURITY_SELINUX|SECURITY_APPARMOR|NF_TABLES|TUN)='
  sec "network"; ip -br addr; ip route
  sec "python"; python3 -c 'import sys,sqlite3,ssl;print(sys.version.split()[0], "sqlite", sqlite3.sqlite_version, ssl.OPENSSL_VERSION)'
  for m in yaml rich jinja2 typer pydantic pytest; do python3 -c "import $m" 2>/dev/null && echo "py-module $m: present" || echo "py-module $m: MISSING"; done
  python3 -m venv --help >/dev/null 2>&1 && echo "venv module: present"
  sec "tools"
  for t in bash git make gcc gawk sed curl wget openssl nano vim tmux ip ss ping tc bridge ssh unshare nsenter systemd-run crontab lsblk losetup fdisk sgdisk mkfs.ext4 mkswap chattr lsattr journalctl dpkg apt gh \
           docker podman shellcheck jq sqlite3 dig nslookup traceroute iperf3 sshd nft iptables firewall-cmd getenforce setfacl getfacl parted lvm mdadm cryptsetup qemu-system-x86_64 virsh VBoxManage kubectl kind minikube rpm dnf lsusb lspci stress-ng pytest uv pipx; do
    p=$(command -v "$t" 2>/dev/null); printf '%-20s %s\n' "$t" "${p:-MISSING}"; done
  sec "versions"; bash --version | head -1; git --version; gcc --version | head -1; openssl version
  sec "docker_presence"; test -S /var/run/docker.sock && echo "docker.sock present" || echo "docker.sock absent"
  sec "apt_candidates"; apt-cache policy docker.io docker-compose-v2 shellcheck jq sqlite3 acl bind9-dnsutils iperf3 qemu-system-x86 podman 2>/dev/null | grep -E '^[a-z]|Candidate|Installed'
  } 2>&1 | redact
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then main "$@"; fi
