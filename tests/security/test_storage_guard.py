"""Storage-target guard (NEG-06, G2 check): host devices and Windows mounts are rejected; lab disks
are resolved only from an observed inventory by serial, never from a device name."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
from tests.conftest import build_test_registry, write_exp

from linuxforge.core.errors import DefinitionError, SafetyViolation
from linuxforge.safety.storage import (
    APPROVED_SIZE_BYTES,
    is_host_storage_target,
    reject_host_storage_args,
    resolve_lab_disk,
)

pytestmark = [pytest.mark.security, pytest.mark.unit]

HOST_TARGETS = [
    "/dev/sda", "/dev/sdb1", "/dev/nvme0n1", "/dev/nvme0n1p3", "/dev/vda", "/dev/vdb", "/dev/xvda",
    "/dev/mmcblk0p1", "/dev/mapper/root", "/dev/dm-0", "/dev/loop0", "/dev/md0", "/dev/disk/by-id/x",
    "/dev/sr0", "/dev/nbd0", "/mnt/c", "/mnt/c/Users", "/mnt/d/", "/media/usb", "/mnt/wslg",
    "C:\\Windows", "D:/data", "\\\\wsl.localhost\\Ubuntu", "/sys/block/sda", "/dev/../dev/sda",
    "/mnt/./c",
]  # fmt: skip


@pytest.mark.parametrize("target", HOST_TARGETS)
def test_host_storage_targets_detected(target: str) -> None:
    assert is_host_storage_target(target)
    with pytest.raises(SafetyViolation, match="host storage"):
        reject_host_storage_args({"device": target}, "step 'x'")


@pytest.mark.parametrize("value", ["probe.txt", "dir/file", "LFDATA1", "/proc/meminfo", "/mnt/lab", "sda", ""])
def test_ordinary_values_pass(value: str) -> None:
    assert not is_host_storage_target(value)


def test_nested_list_values_are_scanned() -> None:
    with pytest.raises(SafetyViolation):
        reject_host_storage_args({"items": ["ok", "/dev/nvme0n1"]}, "step 'x'")


@pytest.mark.parametrize("target", ["/dev/sdb", "/dev/nvme0n1", "/mnt/c"])
def test_definition_naming_a_physical_device_is_rejected_at_load(catalogue_dir: Path, target: str) -> None:
    """G2 check: a storage operation naming /dev/sd*, /dev/nvme* or /mnt/c is rejected by a test."""
    from linuxforge.core import catalogue

    write_exp(catalogue_dir, "EXP-021", operations=f"  - id: c\n    op: const_value\n    args: {{target: '{target}'}}")
    with pytest.raises(DefinitionError, match="host storage"):
        catalogue.load("EXP-021", build_test_registry(), catalogue_dir)


# ---------------------------------------------------------------------------- run-time resolution
GUEST: dict[str, Any] = {
    "blockdevices": [
        {"name": "sr0", "type": "rom", "size": 1073741312, "ro": False, "serial": "QM00005", "mountpoints": [None]},
        {
            "name": "vda",
            "type": "disk",
            "size": 10737418240,
            "ro": False,
            "serial": None,
            "mountpoints": [None],
            "children": [
                {"name": "vda1", "type": "part", "size": 1048576, "ro": False, "serial": None, "mountpoints": [None]},
                {
                    "name": "vda4",
                    "type": "part",
                    "size": 10000000000,
                    "ro": False,
                    "serial": None,
                    "mountpoints": ["/"],
                },
            ],
        },
        {
            "name": "vdb",
            "type": "disk",
            "size": APPROVED_SIZE_BYTES,
            "ro": False,
            "serial": "LFDATA1",
            "mountpoints": [None],
        },
        {
            "name": "vdc",
            "type": "disk",
            "size": APPROVED_SIZE_BYTES,
            "ro": False,
            "serial": "LFDATA2",
            "mountpoints": [None],
        },
        {
            "name": "vdd",
            "type": "disk",
            "size": APPROVED_SIZE_BYTES,
            "ro": False,
            "serial": "LFDATA3",
            "mountpoints": [None],
        },
    ]
}


def _guest() -> dict[str, Any]:
    return copy.deepcopy(GUEST)


def test_approved_blank_disk_resolves_by_serial() -> None:
    d = resolve_lab_disk("LFDATA2", _guest())
    assert (d.serial, d.name, d.size) == ("LFDATA2", "vdc", APPROVED_SIZE_BYTES)


def test_device_name_alone_is_never_enough() -> None:
    g = _guest()
    g["blockdevices"][2]["serial"] = None  # vdb exists, but its ownership is unproven
    with pytest.raises(SafetyViolation, match="exactly one"):
        resolve_lab_disk("LFDATA1", g)


def _mutate(path: list[Any], value: Any) -> dict[str, Any]:
    g = _guest()
    node: Any = g
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return g


@pytest.mark.parametrize(
    ("serial", "guest", "match"),
    [
        ("LFDATA9", _guest(), "not an approved"),
        ("/dev/sdb", _guest(), "not an approved"),
        ("LFDATA1", {"blockdevices": []}, "no block device inventory"),
        ("LFDATA1", _mutate(["blockdevices", 3, "serial"], "LFDATA1"), "exactly one"),
        ("LFDATA1", _mutate(["blockdevices", 2, "size"], 2 * APPROVED_SIZE_BYTES), "size"),
        ("LFDATA1", _mutate(["blockdevices", 2, "type"], "part"), "not a whole disk"),
        ("LFDATA1", _mutate(["blockdevices", 2, "ro"], True), "read-only"),
        ("LFDATA1", _mutate(["blockdevices", 2, "mountpoints"], ["/srv"]), "mounted"),
        (
            "LFDATA1",
            _mutate(["blockdevices", 2, "children"], [{"name": "vdb1", "type": "part", "mountpoints": [None]}]),
            "partitions",
        ),
        ("LFDATA1", _mutate(["blockdevices", 1, "children", 1, "mountpoints"], [None]), "root disk is not visible"),
        (
            "LFDATA1",
            _mutate(["blockdevices", 2, "children"], [{"name": "vdb1", "type": "part", "mountpoints": ["/"]}]),
            "root filesystem",
        ),
    ],
)
def test_unproven_or_unsafe_disks_are_refused(serial: str, guest: dict[str, Any], match: str) -> None:
    with pytest.raises(SafetyViolation, match=match):
        resolve_lab_disk(serial, guest)


def test_partitioned_disk_allowed_only_when_requested() -> None:
    g = _mutate(["blockdevices", 2, "children"], [{"name": "vdb1", "type": "part", "mountpoints": [None]}])
    assert resolve_lab_disk("LFDATA1", g, allow_partitions=True).name == "vdb"
