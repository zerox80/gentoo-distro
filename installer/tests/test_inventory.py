import json

from conftest import ESP, LINUX, disk, inventory, live_usb_stick, part, usb_ssd, windows_bitlocker_disk
from diskguard import from_lsblk_json


def test_bitlocker_laptop_is_recognised():
    inv = inventory(windows_bitlocker_disk())
    nvme = inv.disk("/dev/nvme0n1")
    assert nvme.has_windows and nvme.has_bitlocker and not nvme.is_external
    assert [p.path for p in nvme.esps] == ["/dev/nvme0n1p1"]
    assert inv.partition("/dev/nvme0n1p3").is_bitlocker
    assert all(p.is_protected for p in nvme.partitions)


def test_usb_disk_is_external_even_when_not_flagged_removable():
    # USB SSDs report RM=0; the transport is what gives them away.
    ssd = inventory(disk("sdb", 465, "usb")).disk("/dev/sdb")
    assert ssd.is_external and not ssd.has_data


def test_hotplug_nvme_counts_as_external():
    assert inventory(disk("nvme1n1", 931, "nvme", hotplug=True)).disks[0].is_external


def test_running_medium_is_in_use():
    inv = inventory(live_usb_stick(), usb_ssd())
    assert inv.disk("/dev/sdc").is_in_use
    assert not inv.disk("/dev/sdb").is_in_use


def test_mount_inside_luks_marks_the_partition_as_in_use():
    luks = part("sda2", 100, "crypto_LUKS", LINUX, children=[
        {"name": "cryptroot", "type": "crypt", "mountpoints": ["/"]},
    ])
    inv = inventory(disk("sda", 120, "sata", [part("sda1", 0.5, "vfat", ESP), luks]))
    assert inv.partition("/dev/sda2").is_mounted and inv.disk("/dev/sda").is_in_use


def test_virtual_devices_are_ignored():
    zram = {"name": "zram0", "type": "disk", "size": 8 * 1024**3, "fstype": "swap"}
    loop = {"name": "loop0", "type": "loop", "size": 1, "fstype": "squashfs"}
    rom = {"name": "sr0", "type": "rom", "size": 1}
    assert inventory(zram, loop, rom, disk("sda", 10, "sata")).disks[0].path == "/dev/sda"
    assert len(inventory(zram, loop, rom).disks) == 0


def test_old_util_linux_string_flags_and_single_mountpoint():
    raw = {"blockdevices": [{
        "name": "sdb", "type": "disk", "tran": "usb", "rm": "1", "hotplug": "1",
        "ro": "0", "size": "1000", "children": [
            {"name": "sdb1", "type": "part", "size": "500", "ro": "1",
             "fstype": "vfat", "parttype": ESP.upper(), "mountpoint": "/boot/efi"},
        ],
    }]}
    d = from_lsblk_json(json.dumps(raw)).disks[0]
    assert d.removable and d.hotplug and not d.read_only
    p = d.partitions[0]
    assert p.is_esp and p.read_only and p.mountpoints == ("/boot/efi",)
    assert p.path == "/dev/sdb1" and p.disk == "/dev/sdb"


def test_disk_of_resolves_partitions_and_disks():
    inv = inventory(windows_bitlocker_disk(), usb_ssd())
    assert inv.disk_of("/dev/nvme0n1p3").path == "/dev/nvme0n1"
    assert inv.disk_of("/dev/sdb").path == "/dev/sdb"
    assert inv.disk_of("/dev/nope") is None
