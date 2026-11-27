import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from diskguard import from_lsblk_json  # noqa: E402

ESP = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
MSR = "e3c9e316-0b5c-4db8-817d-f92df00215ae"
MS_DATA = "ebd0a0a2-b9e5-4433-87c0-68b6b72699c7"
WIN_RE = "de94bba4-06d1-4d40-a16a-bfd50179d6ac"
LINUX = "0fc63daf-8483-4772-8e79-3d69d8477de4"
GIB = 1024**3


def part(name, size_gib, fstype=None, parttype=LINUX, mountpoints=None, children=None):
    node = {
        "name": name, "path": f"/dev/{name}", "type": "part", "tran": None,
        "rm": False, "hotplug": False, "ro": False, "size": int(size_gib * GIB),
        "fstype": fstype, "parttype": parttype, "partlabel": None,
        "mountpoints": mountpoints or [None],
    }
    if children:
        node["children"] = children
    return node


def disk(name, size_gib, tran, parts=(), rm=False, hotplug=False, ro=False, fstype=None):
    return {
        "name": name, "path": f"/dev/{name}", "type": "disk", "tran": tran,
        "rm": rm, "hotplug": hotplug, "ro": ro, "size": int(size_gib * GIB),
        "fstype": fstype, "parttype": None, "partlabel": None,
        "mountpoints": [None], "children": list(parts),
    }


def inventory(*disks):
    return from_lsblk_json(json.dumps({"blockdevices": list(disks)}))


def windows_bitlocker_disk(name="nvme0n1", free_linux=False):
    """A typical Windows 11 laptop disk: ESP, MSR, BitLocker C:, recovery."""
    p = f"{name}p"
    parts = [
        part(f"{p}1", 0.25, "vfat", ESP),
        part(f"{p}2", 0.016, None, MSR),
        part(f"{p}3", 650, "BitLocker", MS_DATA),
        part(f"{p}4", 2, "ntfs", WIN_RE),
    ]
    if free_linux:
        parts.append(part(f"{p}5", 200, "ext4", LINUX))
    return disk(name, 953, "nvme", parts)


def windows_plain_disk(name="sda"):
    return disk(name, 500, "sata", [
        part(f"{name}1", 0.1, "vfat", ESP),
        part(f"{name}2", 0.016, None, MSR),
        part(f"{name}3", 400, "ntfs", MS_DATA),
    ])


def usb_ssd(name="sdb", empty=True):
    parts = [] if empty else [part(f"{name}1", 465, "exfat", MS_DATA)]
    return disk(name, 465, "usb", parts, hotplug=True)


def live_usb_stick(name="sdc"):
    return disk(name, 14, "usb", [
        part(f"{name}1", 3, "iso9660", mountpoints=["/run/initramfs/live"]),
        part(f"{name}2", 0.01, "vfat", ESP),
    ], rm=True, hotplug=True, fstype="iso9660")


@pytest.fixture
def laptop():
    """Windows with BitLocker on the internal NVMe, an empty USB SSD, and the
    live USB stick we booted from."""
    return inventory(windows_bitlocker_disk(), usb_ssd(), live_usb_stick())
