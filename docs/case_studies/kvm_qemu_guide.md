# Guided demonstration ADV-02 — KVM/QEMU virtualization and emulation

Status: **DEMONSTRATED** (guided demonstration). The KVM capability probe and the Rocky Linux 9 guest boot have recorded host evidence (below). The guided steps are for students to repeat; they are **not** a LinuxForge experiment and are **not** counted as VERIFIED.

## 1. What was actually executed on this host (evidence)
- **Capability probe.** `linuxforge doctor` probes `/dev/kvm` read/write access. The Phase 0 record `docs/history/phase0/closure_verification_2026-12-08.txt` shows `/dev/kvm` as `root:kvm 0660`, `open(O_RDWR)` OK, and nested virtualization enabled (`kvm_amd.nested=1`).
- **Guest boot.** `scripts/vm_rocky_qualify.sh boot|check|shutdown` boots a disposable Rocky Linux 9.9 guest on a qcow2 overlay of the checksummed GenericCloud image. It uses:

  ```text
  qemu-system-x86_64 -machine q35,accel=kvm -cpu host -smp N -m MiB
    -drive file=root.qcow2,if=none,id=root,format=qcow2 -device virtio-blk-pci,drive=root,bootindex=0
    -drive file=seed.iso,if=virtio,format=raw,readonly=on        # cloud-init NoCloud seed
    -nic user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:PORT-:22   # SSH on loopback only
  ```

  The record `docs/history/day1/rocky_vm_qualification_2026-12-08.txt` contains:
  - the first boot failure ("No bootable device", D1-DEF-002) and its fix (`bootindex=0`, `-boot strict=on`);
  - boot in 45 s;
  - SELinux enforcing in the guest;
  - three blank data disks;
  - a clean shutdown.

## 2. Concepts
- **KVM.** `kvm.ko` plus `kvm_intel`/`kvm_amd` turn Linux into a hypervisor. Each vCPU is a host thread that enters guest mode through `ioctl(KVM_RUN)`. Guest memory is ordinary host process memory, mapped with EPT/NPT. Host tools see a VM as a `qemu-system-*` process: `ps`, `top` and cgroups apply to it.
- **QEMU.** QEMU emulates machines (chipset `q35`, firmware, devices) in user space. With `accel=kvm`, CPU instructions run natively, and QEMU only handles device I/O and VM exits.
- **Emulation without KVM.** `accel=tcg` makes QEMU translate guest instructions to host instructions (dynamic binary translation). It is slower but can run a *different* architecture, for example `qemu-system-aarch64` on an x86 host, or `qemu-arm` user-mode emulation for a single binary.
- **virtio.** Paravirtual devices (virtio-blk, virtio-net) avoid emulating real hardware registers and are much faster than emulated IDE or e1000.
- **qcow2 overlays.** Copy-on-write images on a read-only base. Throwing the overlay away resets the VM; this is how LinuxForge keeps the VM disposable.
- **User-mode networking (`-nic user`).** NAT inside the QEMU process, without host bridges, taps or root. Port forwards bind to 127.0.0.1, so the guest is not reachable from the network.

## 3. Guided steps (to repeat in a lab, without sudo)
1. Check hardware virtualization: `grep -cE 'vmx|svm' /proc/cpuinfo` (non-zero) and `ls -l /dev/kvm`. You need access without root; on this host that comes from the `kvm` group, as recorded in Phase 0.
2. Boot the qualified guest: `scripts/vm_rocky_qualify.sh boot`, then `scripts/vm_rocky_qualify.sh check`.
3. Observe the VM from the host: `ps -o pid,nlwp,rss,cmd -C qemu-system-x86_64`. There is one thread per vCPU plus I/O threads; RSS grows as the guest touches memory.
4. Inside the guest (SSH on the forwarded loopback port): `lscpu` (hypervisor vendor KVM), `lsblk` (virtio `vd*` disks), `getenforce` (Enforcing).
5. Compare with emulation: boot any small image with `accel=tcg` and compare boot time. Then contrast `qemu-system-aarch64 -M virt` (a different architecture, TCG only) with KVM.
6. Shut down: `scripts/vm_rocky_qualify.sh shutdown`. Optionally reset by deleting the overlay; the base image is never modified.

## 4. Safety notes
- No bridges, taps, host firewall rules or root-owned resources are created. Networking stays inside QEMU's user-mode stack.
- Destructive storage experiments (EXP-021…026) would act only on the VM's own blank data disks. They remain **BLOCKED** until the owner authorizes them.
- If `/dev/kvm` reverts to another group after a WSL restart (risk R-03), the boot fails and `doctor` reports it. The project never changes udev rules itself.

## 5. Review questions
1. Why does a KVM guest appear as an ordinary process to `ps` and cgroups on the host?
2. What is the difference between `accel=kvm` and `accel=tcg`, and when is TCG the only option?
3. Why are virtio devices faster than emulated hardware?
4. How does a qcow2 overlay make the VM disposable without re-downloading the image?
