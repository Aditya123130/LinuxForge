"""Storage-target safety guard (NEG-06, SAFE-04, SAFE-11, SAFE-12; Day 2 work package 3).

Two independent layers:

1. **Schema time.** No operation argument in any definition may name a host block device, a
   device-mapper/loop node or a Windows drive mount (``/dev/sd*``, ``/dev/nvme*``, ``/dev/vd*``,
   ``/dev/mapper/*``, ``/mnt/c`` ...). Storage operations never take a device path at all: they
   take a :data:`LabDiskSerial`, the serial of one of the three disposable 1 GiB disks that
   LinuxForge attached to its own Rocky lab VM.

2. **Run time.** Before any storage operation, the disk is resolved from the *observed* block
   device inventory of the lab guest (``lsblk -J -b``), never from a device name:
   exactly one whole disk with that serial, the approved size, writable, not mounted, without
   partitions or holders that are in use, and not the disk that holds the guest's root
   filesystem. Anything unproven is refused.

Destructive storage experiments additionally require owner authorization (A5); this module never
performs any storage change itself.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Literal

from linuxforge.core.errors import SafetyViolation

LabDiskSerial = Literal["LFDATA1", "LFDATA2", "LFDATA3"]
APPROVED_SERIALS: frozenset[str] = frozenset({"LFDATA1", "LFDATA2", "LFDATA3"})
APPROVED_SIZE_BYTES = 1024**3

_HOST_STORAGE_PATTERNS = (
    re.compile(r"^/dev/(sd[a-z]+|hd[a-z]+|vd[a-z]+|xvd[a-z]+|nvme\d+(n\d+)?(p\d+)?|mmcblk\d+(p\d+)?)\d*$"),
    re.compile(r"^/dev/(mapper|md|dm-|loop|disk|block|sr|nbd|zram|ram)"),
    re.compile(r"^/mnt/[A-Za-z](/|$)"),  # WSL drvfs mounts of Windows drives
    re.compile(r"^/(run/)?media(/|$)"),  # removable media
    re.compile(r"^/mnt/wsl(g)?(/|$)"),
    re.compile(r"^[A-Za-z]:[\\/]"),  # a Windows path given directly
    re.compile(r"^\\\\"),  # UNC paths (\\wsl.localhost\..., \\server\share)
    re.compile(r"^/sys/(block|class/block|dev/block)(/|$)"),
    re.compile(r"^/proc/(self/)?mounts$"),
)


def is_host_storage_target(value: str) -> bool:
    """True if ``value`` names (or normalises to) a protected host storage path."""
    if not value:
        return False
    candidates = {value}
    if value.startswith("/"):
        candidates.add(os.path.normpath(value))
    return any(p.match(c) for p in _HOST_STORAGE_PATTERNS for c in candidates)


def iter_strings(value: object) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for k, v in value.items():
            yield from iter_strings(k)
            yield from iter_strings(v)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from iter_strings(item)


def reject_host_storage_args(args: Mapping[str, Any], where: str) -> None:
    """Schema-time layer: refuse any argument that names host storage, whatever the operation."""
    for text in iter_strings(args):
        if is_host_storage_target(text.strip()):
            raise SafetyViolation(
                f"{where}: argument {text!r} names a host storage device or mount; physical devices, "
                "Windows drives and device nodes are never accepted (use an approved lab disk serial)"
            )


@dataclass(frozen=True)
class ResolvedDisk:
    serial: str
    name: str  # kernel name inside the lab guest, e.g. "vdb" (informational only)
    size: int


def _children(dev: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    kids = dev.get("children") or []
    return [k for k in kids if isinstance(k, Mapping)]


def _mounts(dev: Mapping[str, Any]) -> list[str]:
    points = dev.get("mountpoints")
    if points is None and "mountpoint" in dev:
        points = [dev.get("mountpoint")]
    return [p for p in (points or []) if p]


def _subtree_mounts(dev: Mapping[str, Any]) -> list[str]:
    found = list(_mounts(dev))
    for kid in _children(dev):
        found.extend(_subtree_mounts(kid))
    return found


def resolve_lab_disk(serial: str, lsblk: Mapping[str, Any], *, allow_partitions: bool = False) -> ResolvedDisk:
    """Run-time layer: prove that ``serial`` is one of LinuxForge's disposable lab disks.

    ``lsblk`` is the parsed output of ``lsblk -J -b -o NAME,TYPE,SIZE,RO,SERIAL,MOUNTPOINTS`` taken
    inside the lab guest. Raises SafetyViolation whenever ownership or safety is not proven.
    """
    if serial not in APPROVED_SERIALS:
        raise SafetyViolation(f"disk serial {serial!r} is not an approved LinuxForge lab disk")
    devices = lsblk.get("blockdevices")
    if not isinstance(devices, list) or not devices:
        raise SafetyViolation("no block device inventory: disk ownership cannot be proven")
    matches = [d for d in devices if isinstance(d, Mapping) and d.get("serial") == serial]
    if len(matches) != 1:
        raise SafetyViolation(f"expected exactly one disk with serial {serial}, found {len(matches)}")
    disk = matches[0]
    name = str(disk.get("name", ""))
    if disk.get("type") != "disk":
        raise SafetyViolation(f"{serial} is a {disk.get('type')!r}, not a whole disk")
    size = disk.get("size")
    if not isinstance(size, int) or isinstance(size, bool) or size != APPROVED_SIZE_BYTES:
        raise SafetyViolation(f"{serial} has size {size!r}, not the approved {APPROVED_SIZE_BYTES} bytes")
    if disk.get("ro") not in (False, 0, "0"):
        raise SafetyViolation(f"{serial} is read-only")
    roots = [d for d in devices if isinstance(d, Mapping) and "/" in _subtree_mounts(d)]
    if any(r.get("serial") == serial for r in roots):
        raise SafetyViolation(f"{serial} holds the guest root filesystem")
    if not roots:
        raise SafetyViolation("the guest root disk is not visible in the inventory; refusing to guess")
    mounted = _subtree_mounts(disk)
    if mounted:
        raise SafetyViolation(f"{serial} (or a partition on it) is mounted at {sorted(mounted)}")
    if _children(disk) and not allow_partitions:
        raise SafetyViolation(f"{serial} already carries partitions or holders; not blank")
    return ResolvedDisk(serial=serial, name=name, size=size)
