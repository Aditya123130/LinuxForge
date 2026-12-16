#!/usr/bin/env bash
# LinuxForge disposable Rocky Linux 9 lab VM: prepare, boot, read-only qualification, clean shutdown.
#
#   bash scripts/vm_rocky_qualify.sh prepare    # overlay, 3 x 1 GiB data disks, lab SSH key, cloud-init seed
#   bash scripts/vm_rocky_qualify.sh boot       # start QEMU/KVM (2 vCPU, 3 GiB), wait for SSH + cloud-init
#   bash scripts/vm_rocky_qualify.sh check      # read-only guest checks (no storage, network or policy changes)
#   bash scripts/vm_rocky_qualify.sh provision  # guest-only: install lvm2, cryptsetup, firewalld (no storage use)
#   bash scripts/vm_rocky_qualify.sh shutdown   # guest poweroff, wait for QEMU to exit
#   bash scripts/vm_rocky_qualify.sh all        # all of the above in order
#   bash scripts/vm_rocky_qualify.sh destroy    # delete the instance directory (base image is kept)
#
# Safety (docs/safety-boundaries.md, owner approval A5):
# * everything lives in ${XDG_DATA_HOME:-~/.local/share}/linuxforge/vm/ (mode 0700); the verified base image is
#   read-only and only ever used as a qcow2 backing file;
# * data disks are qcow2 *files*; no host block device is attached or touched;
# * QEMU user-mode networking; SSH is forwarded on 127.0.0.1 only; no bridge, tap, firewall or routing change;
# * runs unprivileged (needs read-write /dev/kvm via the kvm group); never uses sudo on the host;
# * the lab key is generated per instance, has no passphrase, never leaves the VM directory and is not tracked.
set -euo pipefail

VMROOT="${XDG_DATA_HOME:-$HOME/.local/share}/linuxforge/vm"
BASE_NAME="Rocky-9-GenericCloud-Base-9.9-20261112.0.x86_64.qcow2"
BASE="$VMROOT/images/$BASE_NAME"
BASE_SHA256="4f88f4209de50813d8054ab97309e7169a580206a0c4ea04f375d36c4846d50e"
INST="$VMROOT/rocky9-lab"
PORT="${LF_VM_SSH_PORT:-2222}"
MEM_MB=3072
CPUS=2
BOOT_TIMEOUT=420

log() { printf '[%s] %s\n' "$(date -u +%H:%M:%SZ)" "$*"; }
die() { log "ERROR: $*" >&2; exit 1; }
[[ $EUID -ne 0 ]] || die "refusing to run as root"

ssh_lab() {
  ssh -i "$INST/lab_ed25519" -p "$PORT" -o BatchMode=yes -o ConnectTimeout=5 -o LogLevel=ERROR \
      -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$INST/known_hosts" lab@127.0.0.1 "$@"
}

running() { [[ -f "$INST/qemu.pid" ]] && kill -0 "$(cat "$INST/qemu.pid")" 2>/dev/null; }

prepare() {
  [[ -r "$BASE" ]] || die "base image missing: $BASE"
  log "verifying base image SHA-256"
  echo "$BASE_SHA256  $BASE" | sha256sum --check --quiet || die "base image checksum mismatch"
  [[ -e "$INST" ]] && die "instance directory exists; run 'destroy' first"
  mkdir -m 700 "$INST"
  qemu-img create -q -f qcow2 -F qcow2 -b "$BASE" "$INST/root.qcow2"
  for n in 1 2 3; do qemu-img create -q -f qcow2 "$INST/data$n.qcow2" 1G; done
  ssh-keygen -q -t ed25519 -N "" -C "linuxforge-lab" -f "$INST/lab_ed25519"
  cat >"$INST/user-data" <<EOF
#cloud-config
hostname: lf-rocky9
fqdn: lf-rocky9.lab.invalid
users:
  - name: lab
    gecos: LinuxForge lab user
    shell: /bin/bash
    lock_passwd: true
    sudo: "ALL=(ALL) NOPASSWD:ALL"
    ssh_authorized_keys:
      - $(cat "$INST/lab_ed25519.pub")
ssh_pwauth: false
disable_root: true
package_update: false
package_upgrade: false
EOF
  printf 'instance-id: lf-rocky9-%s\nlocal-hostname: lf-rocky9\n' "$(date -u +%Y%m%d%H%M%S)" >"$INST/meta-data"
  cloud-localds "$INST/seed.iso" "$INST/user-data" "$INST/meta-data"
  chmod 600 "$INST"/*.qcow2 "$INST/seed.iso"
  log "prepared $(basename "$INST"): overlay on $BASE_NAME, data1..3 (1 GiB qcow2), seed.iso, lab key"
  qemu-img info --backing-chain "$INST/root.qcow2" | grep -E '^(image|file format|virtual size|backing file):' \
    | sed "s#$HOME#<home>#g"
}

boot() {
  running && die "VM already running (pid $(cat "$INST/qemu.pid"))"
  [[ -r /dev/kvm && -w /dev/kvm ]] || die "/dev/kvm is not read-write for this user"
  if ss -ltn | grep -q "127.0.0.1:$PORT "; then die "port $PORT already in use"; fi
  local drives=()
  for n in 1 2 3; do
    drives+=(-drive "file=$INST/data$n.qcow2,if=none,id=data$n,format=qcow2"
             -device "virtio-blk-pci,drive=data$n,serial=LFDATA$n")
  done
  log "starting QEMU/KVM: ${CPUS} vCPU, ${MEM_MB} MiB, user-mode NIC, ssh on 127.0.0.1:$PORT"
  qemu-system-x86_64 -name lf-rocky9 -machine q35,accel=kvm -cpu host -smp "$CPUS" -m "$MEM_MB" \
    -display none -daemonize -pidfile "$INST/qemu.pid" -serial "file:$INST/console.log" \
    -qmp "unix:$INST/qmp.sock,server=on,wait=off" \
    -boot strict=on \
    -drive "file=$INST/root.qcow2,if=none,id=root,format=qcow2" -device virtio-blk-pci,drive=root,bootindex=0 \
    -drive "file=$INST/seed.iso,if=virtio,format=raw,readonly=on" \
    "${drives[@]}" \
    -nic "user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:$PORT-:22"
  local start=$SECONDS
  until ssh_lab true 2>/dev/null; do
    running || die "QEMU exited during boot (see console.log)"
    (( SECONDS - start < BOOT_TIMEOUT )) || die "SSH not reachable after ${BOOT_TIMEOUT}s"
    sleep 5
  done
  log "SSH reachable after $(( SECONDS - start ))s"
  ssh_lab "cloud-init status --wait --long" || true
  log "boot complete after $(( SECONDS - start ))s"
}

check() {
  running || die "VM not running"
  log "guest checks (read-only)"
  ssh_lab 'bash -s' <<'EOF'
set -u
sec() { printf '\n== %s\n' "$1"; }
sec "os-release";       grep -E '^(NAME|VERSION_ID|PRETTY_NAME|ID)=' /etc/os-release
sec "kernel";           uname -s -r -m
sec "cpu/memory";       echo "vcpus=$(nproc)"; free -m | awk 'NR==2{print "mem_total_mib="$2}'
sec "virtualization";   systemd-detect-virt || true
sec "selinux";          getenforce; sestatus | grep -E '^(SELinux status|Loaded policy name|Current mode|Mode from config file)'
sec "firewalld";        rpm -q firewalld || true; printf 'active=%s enabled=%s\n' \
                          "$(systemctl is-active firewalld 2>/dev/null)" "$(systemctl is-enabled firewalld 2>/dev/null)"
sec "block devices";    lsblk -d -n -o NAME,SIZE,TYPE,SERIAL
sec "data disk check";  for s in LFDATA1 LFDATA2 LFDATA3; do
                          d=$(lsblk -d -n -o NAME,SERIAL | awk -v s="$s" '$2==s{print $1}')
                          echo "$s -> ${d:-MISSING} size=$( [ -n "$d" ] && lsblk -d -n -b -o SIZE "/dev/$d")"
                          if [ -n "$d" ]; then  # blkid -p: 0 = signature found, 2 = none, other = probe error
                            sudo -n blkid -p "/dev/$d" >/dev/null 2>&1; rc=$?
                            case $rc in 0) echo "  $d: HAS a signature";; 2) echo "  $d: blank (no signature)";;
                                        *) echo "  $d: probe failed (rc=$rc)";; esac
                          fi
                        done
sec "storage tooling";  for p in lvm2 mdadm cryptsetup parted xfsprogs e2fsprogs; do rpm -q "$p" || true; done
sec "storage commands"; for c in pvcreate vgcreate lvcreate mdadm cryptsetup parted mkfs.xfs mkfs.ext4; do
                          printf '%-10s %s\n' "$c" "$(command -v "$c" || echo absent)"; done
sec "network";          ip -br addr show scope global; ip route show default
sec "ssh";              systemctl is-active sshd
sec "guest sudo";       sudo -n true && echo "passwordless sudo inside the guest: yes"
sec "cloud-init";       cloud-init status
EOF
}

provision() {
  # Guest-only package installation inside the disposable VM (no host change): the GenericCloud image ships
  # without lvm2, cryptsetup and firewalld, which the class C experiments need. No storage is touched.
  running || die "VM not running"
  log "installing lvm2 cryptsetup firewalld inside the guest"
  ssh_lab "sudo -n dnf -y -q install lvm2 cryptsetup firewalld && rpm -q lvm2 cryptsetup firewalld"
  log "enabling firewalld in the guest (default zone keeps ssh open)"
  ssh_lab "sudo -n systemctl enable --now firewalld && sudo -n firewall-cmd --state && \
           sudo -n firewall-cmd --get-default-zone && sudo -n firewall-cmd --list-services"
}

shutdown_vm() {
  running || { log "VM not running"; return 0; }
  local pid; pid=$(cat "$INST/qemu.pid")
  log "requesting guest poweroff"
  ssh_lab "sudo systemctl poweroff" 2>/dev/null || true
  local start=$SECONDS
  while kill -0 "$pid" 2>/dev/null; do
    if (( SECONDS - start > 120 )); then
      log "WARNING: guest did not power off within 120s; terminating QEMU (UNCLEAN shutdown)"
      kill -TERM "$pid"; sleep 3; return 1
    fi
    sleep 2
  done
  log "QEMU exited after $(( SECONDS - start ))s: clean guest shutdown"
  rm -f "$INST/qemu.pid"
}

destroy() {
  running && die "VM is running; shut it down first"
  [[ -d "$INST" ]] || { log "nothing to destroy"; return 0; }
  local f
  for f in root.qcow2 data1.qcow2 data2.qcow2 data3.qcow2 seed.iso user-data meta-data lab_ed25519 \
           lab_ed25519.pub known_hosts console.log qemu.pid qmp.sock; do rm -f "${INST:?}/$f"; done
  rmdir "$INST" || die "instance directory contains unexpected files; left in place"
  log "instance destroyed (base image kept)"
}

case "${1:-}" in
  prepare) prepare ;;
  boot) boot ;;
  check) check ;;
  provision) provision ;;
  shutdown) shutdown_vm ;;
  destroy) destroy ;;
  all) prepare; boot; check; provision; check; shutdown_vm ;;
  *) sed -n '2,11p' "$0"; exit 2 ;;
esac
