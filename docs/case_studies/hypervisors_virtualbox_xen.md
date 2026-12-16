# Case study ADV-03 — Hypervisors: VirtualBox, Xen and the Type 1 / Type 2 distinction

Status: **DOCUMENTED** (case study, not executed). Syllabus: virtualization (SYL p.3).

## 1. What a hypervisor does
A hypervisor (virtual machine monitor) multiplexes one physical machine among several guest operating systems. Each guest gets virtual CPUs, memory, and devices. The hypervisor has to provide three things:

- **Isolation:** a guest cannot read or corrupt another guest or the host.
- **Equivalence:** the guest behaves essentially as on real hardware.
- **Efficiency:** most guest instructions run natively, without interpretation.

Modern x86 CPUs make this practical with hardware extensions:

- **Intel VT-x / AMD-V** for CPU virtualization (a guest mode with VM exits to the hypervisor);
- **EPT / NPT** (second-level address translation) for memory;
- an **IOMMU** (VT-d / AMD-Vi) for safe device pass-through.

## 2. Type 1 versus Type 2

| | Type 1 ("bare metal") | Type 2 ("hosted") |
|---|---|---|
| Runs on | Hardware directly | A conventional host OS |
| Examples | Xen, VMware ESXi, Microsoft Hyper-V | Oracle VirtualBox, VMware Workstation, QEMU without KVM |
| Device drivers | In the hypervisor or a privileged service domain | Supplied by the host OS |
| Typical use | Servers, clouds, consolidation | Desktops, development, teaching |
| Trusted computing base | Smaller host-side stack, but the hypervisor is critical | Includes the whole host OS |

The classification is a simplification. **KVM** turns the Linux kernel itself into a hypervisor: a kernel module exposes `/dev/kvm`, and QEMU supplies device emulation in user space. It is therefore often called Type 1 (the kernel is the hypervisor) even though a full general-purpose OS runs alongside. **Hyper-V** is also relevant here: the WSL2 environment LinuxForge runs in is itself a lightweight VM on Hyper-V, which is why LinuxForge records `wsl: true` in its evidence and treats timing results as host-specific.

## 3. Xen
- **Architecture.** A small hypervisor boots first. A privileged domain, **dom0** (normally Linux), holds the device drivers and the toolstack. Unprivileged guests are **domU**.
- **Virtualization modes:**
  - **PV (paravirtualization):** guests are modified to make hypercalls instead of privileged instructions;
  - **HVM:** hardware-assisted, unmodified guests, with device emulation by QEMU in dom0 or a stub domain;
  - **PVH:** hardware virtualization for CPU and memory, PV interfaces for I/O, and no emulated legacy devices.
- **I/O.** I/O uses a split driver model: a frontend driver in domU talks through shared-memory rings and event channels to a backend driver in dom0 (or a driver domain).
- **Toolstack.** `xl` is the current toolstack. "XE" in the syllabus refers to the `xe` CLI of XenServer / XCP-ng (the Citrix and community distributions), which manages hosts, VMs, storage repositories and networks through the XAPI service.
- **Strengths:** small hypervisor TCB, driver isolation possible (driver domains), mature in large clouds (historically the basis of early Amazon EC2).

## 4. VirtualBox
- **Architecture.** VirtualBox is a Type 2 hypervisor: kernel modules on the host (`vboxdrv` and network filter modules) plus user-space VM processes. It uses VT-x/AMD-V when available.
- **Guest support.** Guest Additions provide paravirtual drivers (display, shared folders, time sync).
- **Networking modes:**
  - NAT (default; the guest is reachable only through port forwarding);
  - NAT Network;
  - Bridged (the guest appears on the physical LAN);
  - Host-only;
  - Internal.

  Choosing the mode is a security decision. Bridged mode exposes the guest to the LAN, and port forwards should bind to 127.0.0.1, which is the same rule LinuxForge applies to its Docker lab.
- **Storage.** VDI/VMDK/VHD disk images, with snapshots and linked clones.
- **Coexistence.** On a Windows host with Hyper-V enabled (for example for WSL2), VirtualBox runs on top of the Windows Hypervisor Platform with reduced performance. This interaction is a common source of confusion in labs.

## 5. Comparison relevant to a Linux lab

| Concern | Xen | VirtualBox | KVM/QEMU (used by LinuxForge for the Rocky VM) |
|---|---|---|---|
| Install footprint | Hypervisor + dom0 | Application + kernel modules | Kernel module + user-space QEMU |
| Performance | Near native with PV/PVH I/O | Good for desktops | Near native with virtio |
| Isolation boundary | Hypervisor, driver domains | Host OS + hypervisor | Host kernel + QEMU process (sandboxable) |
| Snapshot/rollback | Yes (toolstack) | Yes (GUI/CLI) | Yes (qcow2 overlays; used for the disposable VM) |
| Fit for a disposable lab | Heavy | Easy on a desktop | Used in LinuxForge (`scripts/vm_rocky_qualify.sh`) |

## 6. Containers are not VMs
Containers (Docker, Podman) share the host kernel and isolate with namespaces and cgroups. VMs run their own kernel on virtual hardware. LinuxForge therefore keeps two rules (the environment classes in `docs/safety-boundaries.md`):

- class B work, which needs a kernel interface but no kernel changes, runs in rootless containers;
- class C work, which changes kernel-level or system configuration (SELinux, firewalld, partitioning, network configuration), runs only in a disposable VM.

## 7. Review questions
1. Why does a Type 2 hypervisor inherit the host OS's vulnerabilities, and why does that matter less for a single-user teaching laptop than for a multi-tenant server?
2. What problem does second-level address translation (EPT/NPT) solve compared with shadow page tables?
3. In Xen, why can a driver bug in a driver domain not crash other guests, while the same bug in dom0 can?
4. Which VirtualBox network mode makes a vulnerable guest service reachable from the LAN, and how would you prevent it?
