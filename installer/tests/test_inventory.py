import json

import pytest

from disks import (
    ESP, LINUX, automounted_usb_ssd, disk, inventory, live_usb_stick, part, usb_ssd,
    windows_bitlocker_disk,
)
from diskguard import from_lsblk_json
from diskguard.inventory import is_user_mount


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


def test_live_stick_is_recognised_by_the_mount_on_the_disk_itself():
    # The ISO 9660 volume of the hybrid image is on the whole device; neither of
    # its two small partitions is mounted, so only the disk node says so.
    stick = inventory(live_usb_stick()).disk("/dev/sdc")
    assert stick.fstype == "iso9660" and not any(p.is_mounted for p in stick.partitions)
    assert stick.mountpoints == ("/run/initramfs/live",)
    assert stick.is_live_medium and stick.is_in_use
    assert "installation medium" in stick.in_use_reason


def test_mount_on_a_device_stacked_directly_on_the_disk_is_in_use():
    whole_disk_luks = disk("sda", 120, "sata", [
        {"name": "cryptroot", "type": "crypt", "mountpoints": ["/"],
         "children": [{"name": "swap", "type": "lvm", "mountpoints": ["[SWAP]"]}]},
    ])
    d = inventory(whole_disk_luks).disk("/dev/sda")
    assert d.mountpoints == ("/", "[SWAP]") and d.is_in_use and not d.is_live_medium


@pytest.mark.parametrize("mountpoint, user", [
    ("/run/media/liveuser/Data", True),
    ("/media/Data", True),
    ("/mnt", True),
    ("/mnt/backup", True),
    ("/", False),
    ("/boot", False),
    ("/boot/efi", False),
    ("/home", False),
    ("/var/lib/containers", False),
    ("[SWAP]", False),
    ("/run/initramfs/live", False),
    ("/run/mediakit", False),       # only the directory itself and below count
    ("/mntx", False),
])
def test_only_desktop_mount_points_are_user_mounts(mountpoint, user):
    assert is_user_mount(mountpoint) is user


def test_a_mount_by_the_desktop_does_not_make_the_disk_in_use():
    ssd = inventory(automounted_usb_ssd()).disk("/dev/sdb")
    assert ssd.user_mounts == ("/run/media/liveuser/Data",)
    assert not ssd.is_in_use and not ssd.partitions[0].is_in_use and ssd.partitions[0].is_mounted


@pytest.mark.parametrize("mountpoints", [["/"], ["/home"], ["[SWAP]"], ["/run/media/liveuser/Data", "/home"]])
def test_any_other_mount_of_a_partition_makes_the_disk_in_use(mountpoints):
    d = inventory(disk("sda", 100, "sata", [part("sda1", 100, "btrfs", LINUX, mountpoints=mountpoints)]))
    assert d.disk("/dev/sda").is_in_use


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


def test_partition_table_type_is_read_from_the_disk_node():
    raw = {"blockdevices": [
        disk("sda", 100, "sata", [part("sda1", 100, "ext4", LINUX)]),
        disk("sdb", 100, "sata", [part("sdb1", 100, "ext4", "0x83")], table="DOS"),
        disk("sdc", 100, "sata"),
        {"name": "sdd", "type": "disk", "size": 1},       # an lsblk without PTTYPE
    ]}
    sda, sdb, sdc, sdd = from_lsblk_json(json.dumps(raw)).disks
    assert (sda.table, sdb.table, sdc.table, sdd.table) == ("gpt", "dos", "", "")
    assert (sda.table_label, sdb.table_label, sdd.table_label) == ("GPT", "MBR", "unknown")


def test_lsblk_is_asked_for_the_partition_table_type():
    from diskguard.inventory import LSBLK_COLUMNS
    assert "PTTYPE" in LSBLK_COLUMNS.split(",")


def test_a_drive_is_told_from_another_one_by_what_it_says_about_itself():
    first = disk("sdb", 100, "usb", [part("sdb1", 100, "exfat", LINUX)], hotplug=True)
    first.update(serial="  S3F5NX0T123456 ", wwn="0x5002538d41234567", model="Portable SSD")
    swapped = dict(first, serial="OTHER-DRIVE-0000", wwn="")
    unnamed = disk("sdc", 100, "usb", hotplug=True)            # states no serial and no WWN
    a, b, c = from_lsblk_json(json.dumps({"blockdevices": [first, swapped, unnamed]})).disks
    assert (a.serial, a.wwn) == ("S3F5NX0T123456", "0x5002538d41234567")
    assert a.identity != b.identity
    assert c.identity == "|||" + str(100 * 1024**3)            # still comparable: size alone


def test_lsblk_is_asked_for_serial_number_and_wwn():
    from diskguard.inventory import LSBLK_COLUMNS
    assert {"SERIAL", "WWN"} <= set(LSBLK_COLUMNS.split(","))
