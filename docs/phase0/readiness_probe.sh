#!/usr/bin/env bash
# LinuxForge Phase 0 readiness probe: Docker installation readiness, systemd degraded
# state, KVM usability. READ-ONLY: no installs, no sudo, no service or group changes.
# apt-get -s only SIMULATES. Output is redacted with the same filter as env_probe.sh.
# Usage: bash docs/phase0/readiness_probe.sh > docs/phase0/readiness_probe_<date>.txt
# Revision 2 (2026-12-08): adds installed Docker state, docker group, cgroup delegation, /dev/kvm group/open test.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=env_probe.sh
source "$HERE/env_probe.sh"
UC=/sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service

{
sec "probe_time_utc"; date -u +%Y-%m-%dT%H:%M:%SZ

sec "docker.apt_sources"
cat /etc/apt/sources.list.d/*.sources 2>/dev/null | grep -E '^(Types|URIs|Suites|Components|Signed-By)'
ls /etc/apt/sources.list.d/
sec "docker.apt_index_age (Packages files)"
find /var/lib/apt/lists -name '*resolute*_binary-amd64_Packages' -printf '%TY-%Tm-%Td %f\n' 2>/dev/null | sort
sec "docker.candidates"
apt-cache policy docker.io docker-compose-v2 docker-buildx containerd runc docker-ce docker-ce-cli containerd.io \
  podman-docker rootlesskit slirp4netns passt uidmap dbus-user-session fuse-overlayfs 2>/dev/null | grep -E '^[a-z]|Installed|Candidate'
sec "docker.declared_relations"
apt-cache depends docker.io 2>/dev/null | grep -E 'Depends|Recommends|Conflicts|Breaks'
sec "docker.installed_conflicts"
dpkg -l 2>/dev/null | awk '$1=="ii"' | grep -E ' (docker|containerd|runc|podman|moby|nerdctl|lxd|lxc)' || echo "none installed"
command -v snap >/dev/null && { snap list 2>&1 | head -5; }
getent group docker || echo "group docker: absent"
test -S /var/run/docker.sock && echo "docker.sock present" || echo "docker.sock absent"
ls "/mnt/c/Program Files/Docker" >/dev/null 2>&1 && echo "Docker Desktop (Windows): present" || echo "Docker Desktop (Windows): absent"
sec "docker.simulate_with_recommends (apt-get -s)"
apt-get -s install docker.io docker-compose-v2 2>&1 | grep -E 'newly installed|^Inst' | sed 's/ \[.*//'
sec "docker.simulate_no_recommends (apt-get -s)"
apt-get -s install --no-install-recommends docker.io docker-compose-v2 2>&1 | grep -E 'newly installed|^Inst' | sed 's/ \[.*//'
sec "docker.installed_state (revision 2)"
command -v docker >/dev/null && docker --version; docker compose version 2>&1 | head -1
for u in docker.service docker.socket containerd.service; do echo "$u: $(systemctl is-active "$u" 2>&1) / $(systemctl is-enabled "$u" 2>&1)"; done
ls -l /var/run/docker.sock 2>&1
id -nG | tr ' ' '\n' | grep -qx docker && echo "current user in group docker: yes" || echo "current user in group docker: no"
if out=$(timeout 10 docker version --format '{{.Server.Version}}' 2>&1); then echo "docker API reachable by current user: yes (server $out)"; else echo "docker API reachable by current user: no ($(tail -1 <<<"$out" | cut -c1-90))"; fi
echo "user manager cgroup delegation: $(cat "/sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service/cgroup.subtree_control" 2>&1)"
for f in /usr/share/docker.io/contrib/*rootless*; do [[ -e "$f" ]] && echo "rootless tool shipped: ${f##*/}"; done
sec "docker.rootless_prereqs"
grep -E "^$(id -un):" /etc/subuid /etc/subgid || echo "no subuid/subgid entries"
for t in newuidmap newgidmap rootlesskit slirp4netns pasta fuse-overlayfs; do printf '%-16s %s\n' "$t" "$(command -v $t || echo MISSING)"; done
echo "user manager (needed for rootless systemd unit + cgroup delegation): $(systemctl is-active "user@$(id -u).service" 2>&1)"

sec "systemd.state"; systemctl is-system-running 2>&1
systemctl list-units --state=failed --all --no-legend --no-pager
sec "systemd.user_manager_properties"
systemctl show "user@$(id -u).service" -p Result -p NRestarts -p Delegate -p DelegateControllers -p StateChangeTimestamp --no-pager
sec "systemd.user_manager_journal_this_boot (user is in group adm)"
echo "failure count: $(journalctl -b -u "user@$(id -u).service" --no-pager 2>/dev/null | grep -c 'Failed with result')"
journalctl -b -u "user@$(id -u).service" --no-pager -o short-iso 2>&1 | head -4
journalctl -b -u "user@$(id -u).service" --no-pager -o short-iso 2>&1 | tail -4
sec "systemd.user_manager_cgroup"
echo "service cgroup.procs: [$(tr '\n' ' ' <"$UC/cgroup.procs" 2>&1)]"
echo "init.scope cgroup.procs (0 = PID outside this PID namespace): [$(tr '\n' ' ' <"$UC/init.scope/cgroup.procs" 2>&1)]"
echo "init.scope pids.current: $(cat "$UC/init.scope/pids.current" 2>&1)"
echo "init.scope populated: $(grep populated "$UC/init.scope/cgroup.events" 2>&1)"
echo "service subtree_control: $(cat "$UC/cgroup.subtree_control" 2>&1)"
sec "systemd.session"
echo "XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-unset}"; ls -ld "/run/user/$(id -u)" 2>&1
sec "systemd.running_services"
systemctl list-units --type=service --state=running --no-legend --no-pager | awk '{print $1}'

sec "kvm.device"; ls -l /dev/kvm 2>&1
{ test -r /dev/kvm && test -w /dev/kvm; } && echo "openable by current user: yes" || echo "openable by current user: no"
id -nG | tr ' ' '\n' | grep -qx kvm && echo "current user in group kvm: yes" || echo "current user in group kvm: no"
g=$(stat -c %g /dev/kvm 2>/dev/null); echo "device gid: ${g:-?} ($(getent group "${g:-x}" | cut -d: -f1)); group kvm gid: $(getent group kvm | cut -d: -f3)"
grep -h 'KERNEL=="kvm"' /usr/lib/udev/rules.d/*.rules /etc/udev/rules.d/*.rules 2>/dev/null
python3 -c "import os;os.close(os.open('/dev/kvm',os.O_RDWR));print('open(/dev/kvm, O_RDWR): OK')" 2>&1 | tail -1
sec "kvm.modules"; lsmod | grep -E '^kvm' || echo "no kvm modules"
for f in nested npt avic; do echo "kvm_amd.$f=$(cat /sys/module/kvm_amd/parameters/$f 2>/dev/null || echo unknown)"; done
grep -o -m1 -w -E 'svm|vmx' /proc/cpuinfo
sec "kvm.userspace"
for t in qemu-system-x86_64 qemu-img virsh virt-install cloud-localds genisoimage; do printf '%-20s %s\n' "$t" "$(command -v $t || echo MISSING)"; done
apt-cache policy qemu-system-x86 qemu-utils cloud-image-utils libvirt-daemon-system 2>/dev/null | grep -E '^[a-z]|Candidate'
sec "hypervisors.windows_host (path presence only)"
for p in "/mnt/c/Program Files/Oracle/VirtualBox" "/mnt/c/Program Files/VMware" "/mnt/c/Windows/System32/vmcompute.exe"; do
  [[ -e "$p" ]] && echo "present: $p" || echo "absent:  $p"; done
} 2>&1 | redact
