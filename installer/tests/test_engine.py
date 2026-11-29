"""The engine against a made-up machine: no command is really run.

``FakeMachine`` stands in for ``subprocess`` and for ``lsblk``. It records every
command, so a test can say what happened and in which order."""
import json

import pytest

from disks import MS_DATA, disk, inventory, part, windows_bitlocker_disk
from oboro_installer import engine
from oboro_installer.engine import InstallError

USER_MOUNT = "/run/media/liveuser/Data"

# What `sfdisk --dump` prints for a GPT disk.
SFDISK_DUMP = """label: gpt
label-id: 6B1B0E4A-7C0D-4B53-9D7C-1F7A5E3C2A10
device: {disk}
unit: sectors
first-lba: 34
last-lba: 976773134
sector-size: 512

{disk}1 : start=        2048, size=   976771087, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, uuid=0D5F3A6E-2B7C-4E8A-9C41-5A1B7E6F3D20, name="Data"
"""


class FakeMachine:
    def __init__(self, tmp_path, monkeypatch, mounts=(), system_mounts=(), stuck=(), busy=()):
        self.commands: list[list[str]] = []
        self.mounts = list(mounts)               # of /dev/sdb1
        self.system_mounts = list(system_mounts)
        self.stuck = set(stuck)    # umount "works", the mount stays
        self.busy = set(busy)      # umount fails
        monkeypatch.setattr(engine, "STATE_DIR", tmp_path / "state")
        monkeypatch.setattr(engine, "STATE_FILE", tmp_path / "state" / "state.json")
        monkeypatch.setattr(engine, "LOG_FILE", tmp_path / "state" / "install.log")
        monkeypatch.setattr(engine, "TARGET", tmp_path / "target")
        monkeypatch.setattr(engine, "scan", self.scan)
        monkeypatch.setattr(engine, "run", self.run)
        monkeypatch.setattr(engine, "detect_firmware", lambda: engine.Firmware.UEFI)
        monkeypatch.setattr(engine, "_find_by_label",
                            lambda disk_path, label: "/dev/sdb2" if "root" in label else "/dev/sdb1")

    def scan(self):
        mounts = self.mounts + self.system_mounts
        usb = disk("sdb", 465, "usb", [
            part("sdb1", 465, "exfat", MS_DATA, mountpoints=mounts or None),
        ], hotplug=True)
        return inventory(windows_bitlocker_disk(), usb)

    def run(self, argv, *, stdin=None, check=True):
        argv = [str(a) for a in argv]
        self.commands.append(argv)
        if argv[0] == "umount":
            if argv[1] in self.busy:
                if check:
                    raise InstallError(f"umount failed (32): {argv[1]}: target is busy.")
                return ""
            if argv[1] not in self.stuck and argv[1] in self.mounts:
                self.mounts.remove(argv[1])
        if argv[:2] == ["blockdev", "--getro"]:
            return "1\n"
        if argv[:2] == ["sfdisk", "--dump"]:
            return SFDISK_DUMP.replace("{disk}", argv[2])
        if argv[:2] == ["sfdisk", "--json"]:
            return json.dumps({"partitiontable": {"label": "gpt", "partitions": []}})
        if argv[0] == "efibootmgr":
            return "BootOrder: 0001\nBoot0001* Windows Boot Manager\n"
        if argv[:2] == ["blkid", "-s"]:
            return "3F2A-91C4\n"
        return ""

    def ran(self, *prefix):
        return [i for i, c in enumerate(self.commands) if c[:len(prefix)] == list(prefix)]


def write_request(tmp_path, **changes):
    raw = {"scenario": "isolated", "target_disk": "/dev/sdb", "confirmed_erase_of": "/dev/sdb"}
    raw.update(changes)
    path = tmp_path / "request.json"
    path.write_text(json.dumps(raw))
    return path


# --- disks the desktop mounted ------------------------------------------------

def test_desktop_mounts_of_the_target_are_undone_innermost_first(tmp_path, monkeypatch):
    nested = USER_MOUNT + "/backup"
    machine = FakeMachine(tmp_path, monkeypatch, mounts=[USER_MOUNT, nested])
    inv = engine.release_user_mounts("/dev/sdb")
    assert [c[1] for c in machine.commands if c[0] == "umount"] == [nested, USER_MOUNT]
    assert inv.disk("/dev/sdb").all_mountpoints == ()


def test_a_mount_that_cannot_be_undone_stops_with_the_reason(tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch, mounts=[USER_MOUNT], busy=[USER_MOUNT])
    with pytest.raises(InstallError, match="target is busy"):
        engine.release_user_mounts("/dev/sdb")


def test_a_mount_that_stays_after_umount_stops_the_installation(tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch, mounts=[USER_MOUNT], stuck=[USER_MOUNT])
    with pytest.raises(InstallError, match="still mounted"):
        engine.release_user_mounts("/dev/sdb")


def test_a_disk_the_system_runs_from_is_never_unmounted(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, mounts=[USER_MOUNT], system_mounts=["/home"])
    with pytest.raises(InstallError, match="running now"):
        engine.release_user_mounts("/dev/sdb")
    assert machine.ran("umount") == []


def test_prepare_unmounts_before_it_blocks_backs_up_or_writes(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, mounts=[USER_MOUNT])
    engine.prepare(write_request(tmp_path))
    umount = machine.ran("umount", USER_MOUNT)[0]
    assert umount < machine.ran("sfdisk", "--dump")[0]
    assert umount < machine.ran("blockdev", "--setro")[0]
    assert umount < machine.ran("sfdisk", "--wipe")[0]


def test_prepare_writes_nothing_when_the_desktop_mount_cannot_be_undone(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, mounts=[USER_MOUNT], busy=[USER_MOUNT])
    with pytest.raises(InstallError, match="target is busy"):
        engine.prepare(write_request(tmp_path))
    assert not any(c[0] in ("blockdev", "mkfs.vfat", "mkfs.btrfs", "wipefs")
                   or c[:2] == ["sfdisk", "--wipe"] for c in machine.commands)
