# VM storage experiments EXP-021…026: procedure (DRAFT, not executed)

**Status: DRAFT. Not executed. EXP-021…026 are BLOCKED.**

Running any of them needs two things that do not exist yet:

- owner authorization for destructive storage operations (CLAUDE.md, docs/safety-boundaries.md);
- the VM storage backend, which is Day 3+ work.

This document describes how the experiments will run once both are in place. It is a plan, not evidence.

## Scope and environment (class C only)

| Item | Value |
|---|---|
| Guest | Rocky Linux 9 lab VM `rocky9-lab` (`scripts/vm_rocky_qualify.sh`), data in `~/.local/share/linuxforge/vm/` |
| Targets | Three disposable data disks attached by LinuxForge, serials `LFDATA1`, `LFDATA2`, `LFDATA3`, each exactly 1 GiB (1073741824 bytes), backed by qcow2 files in the VM directory |
| Never | Host disks, WSL virtual disks, Windows drives, the guest's root disk, any device named by path |

## Safety gate (implemented and tested; `src/linuxforge/safety/storage.py`)

1. **Definition load.** Any argument naming a host storage path is rejected before anything runs. This covers `/dev/sd*`, `/dev/nvme*`, `/dev/vd*`, `/dev/mapper/*`, `/dev/loop*`, `/mnt/<drive>`, `/media`, UNC and Windows paths. Tests: `tests/security/test_storage_guard.py`, 51 tests, including the G2 test `test_definition_naming_a_physical_device_is_rejected_at_load`.
2. **Run time, inside the guest.** `resolve_lab_disk(serial, lsblk_json)` resolves a disk from `lsblk -J -b` output, never from a device name. It refuses unless all of the following hold:
   - the serial is one of the approved three;
   - exactly one whole disk has that serial;
   - its size is exactly 1 GiB;
   - it is not read-only and not mounted;
   - it has no partitions, unless the step explicitly allows them;
   - it is not the disk that holds `/`.
3. **Re-resolution.** The device node is re-resolved before every destructive step, because guest device names (`vdb`, `vdc`, …) may change between boots.
4. **Reset afterwards.** Each experiment ends by returning the disks to their unpartitioned state. Recreating the qcow2 data files from scratch is the fallback reset; it is done only by `scripts/vm_rocky_qualify.sh` and only for files it created.

## Planned procedure per experiment (guest commands run over SSH by registered handlers only)

| EXP | Topic | Steps on the resolved disk(s) | Assertions (planned) |
|---|---|---|---|
| 021 | Partitioning (GPT/MBR) | `parted -s <disk> mklabel gpt`, `mkpart` ×2; a second disk with `mklabel msdos`, primary + extended + logical | `lsblk` shows the expected partitions and sizes; `parted print` table type |
| 022 | Filesystem creation and mounting | `mkfs.xfs` / `mkfs.ext4` on the partitions; mount under `/mnt/lf-*` in the guest; fstab entry with `nofail` written, verified by `findmnt --verify`, then removed | `findmnt` shows the mounts; a file round-trips; unmount succeeds |
| 023 | Swap | `mkswap` + `swapon` on a partition; `swapon --show`; `swapoff` | swap size increases, then returns to the baseline |
| 024 | LVM | `pvcreate` on two disks, `vgcreate lfvg`, `lvcreate`, `lvextend -r` | `pvs`/`vgs`/`lvs` values; the filesystem grows |
| 025 | RAID (md) | `mdadm --create /dev/md/lf --level=1 --raid-devices=2`; fail and remove a member; re-add | `/proc/mdstat` shows degraded, then recovering or clean |
| 026 | LUKS | `cryptsetup luksFormat` with a run-generated key file (never recorded); `open`; mkfs; mount; `close` | `cryptsetup status`; data is unreadable without opening |

Every experiment's cleanup does the following:

- unmount everything it mounted;
- turn its swap off;
- deactivate and remove its VG, PVs and md arrays;
- close its LUKS mappings;
- wipe signatures with `wipefs -a` on the resolved data disks only;
- re-check with `lsblk` that the disks are back to bare 1 GiB disks.

## What is needed before execution

- Owner authorization for destructive storage in the VM (recorded in `docs/history/development/PROGRESS_TRACKER.md`).
- The VM backend:
  - guest SSH transport;
  - a guest-side `lsblk` probe feeding `resolve_lab_disk`;
  - registered storage handlers that take a `LabDiskSerial`, never a path.
- A dry run against the VM, with all disks unpartitioned, that proves the resolver picks only `LFDATA*` disks.
