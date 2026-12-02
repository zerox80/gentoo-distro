"""The engine against a made-up machine: no command is really run.

``FakeMachine`` stands in for ``subprocess`` and for ``lsblk``. It records every
command, so a test can say what happened and in which order."""
import json
import re
from pathlib import Path

import pytest

from disks import ESP, LINUX, MS_DATA, disk, inventory, part, windows_bitlocker_disk, windows_plain_disk
from oboro_installer import engine, system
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
    def __init__(self, tmp_path, monkeypatch, mounts=(), system_mounts=(), stuck=(), busy=(),
                 fail=None, dump=None, machine=None):
        self.commands: list[list[str]] = []
        self.build = machine       # (mountpoints of sdb1) -> lsblk's picture of the machine
        self.fail = fail or {}     # command prefix -> error message
        self.dump = dump           # None: a real-looking dump; else what `sfdisk --dump` prints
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
        if self.build:
            return self.build(mounts)
        usb = disk("sdb", 465, "usb", [
            part("sdb1", 465, "exfat", MS_DATA, mountpoints=mounts or None),
        ], hotplug=True)
        return inventory(windows_bitlocker_disk(), usb)

    def run(self, argv, *, stdin=None, check=True):
        argv = [str(a) for a in argv]
        self.commands.append(argv)
        for prefix, message in self.fail.items():
            if argv[:len(prefix)] == list(prefix):
                if check:
                    raise InstallError(f"{argv[0]} failed (1): {message}")
                return ""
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
            return SFDISK_DUMP.replace("{disk}", argv[2]) if self.dump is None else self.dump
        if argv[:2] == ["sfdisk", "--json"]:
            return json.dumps({"partitiontable": {"label": "gpt", "partitions": []}})
        if argv[0] == "efibootmgr":
            return "BootOrder: 0001\nBoot0001* Windows Boot Manager\n"
        if argv[:2] == ["blkid", "-s"]:
            return "3F2A-91C4\n"
        if argv[0] == "lsblk" and "PARTN" in argv:
            return re.search(r"(\d+)$", argv[-1]).group(1) + "\n"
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


# --- the backup made before the first write ---------------------------------------

def backups(tmp_path):
    return sorted((tmp_path / "state" / "backup").iterdir())


def test_the_partition_tables_are_saved_before_the_first_write(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch)
    engine.prepare(write_request(tmp_path))
    run_dir, = backups(tmp_path)
    assert (run_dir / "sdb.sfdisk").read_text().startswith("label: gpt")
    assert (run_dir / "nvme0n1.sfdisk").read_text().startswith("label: gpt")
    assert machine.ran("sfdisk", "--dump", "/dev/sdb")[0] < machine.ran("sfdisk", "--wipe")[0]


def test_a_retry_leaves_the_backup_of_the_first_attempt_alone(tmp_path, monkeypatch):
    # Attempt 1 writes a new table and fails later; the disk now holds the new
    # partitions. Attempt 2 dumps *that* table: it must not replace the first.
    before = SFDISK_DUMP.replace("{disk}", "/dev/sdb")
    after = before + '/dev/sdb2 : start=   976773120, size=    33554432, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4\n'
    machine = FakeMachine(tmp_path, monkeypatch, fail={("mkfs.btrfs",): "no space"}, dump=before)
    with pytest.raises(InstallError):
        engine.prepare(write_request(tmp_path))
    first, = backups(tmp_path)
    machine.dump, machine.fail = after, {}
    engine.prepare(write_request(tmp_path))
    second, = set(backups(tmp_path)) - {first}
    assert (first / "sdb.sfdisk").read_text() == before
    assert (second / "sdb.sfdisk").read_text() == after


@pytest.mark.parametrize("fail, dump", [
    ({("sfdisk", "--dump", "/dev/sdb"): "cannot open /dev/sdb"}, None),
    ({}, ""),
    ({}, "sfdisk: /dev/sdb: does not contain a recognized partition table\n"),
])
def test_a_backup_that_failed_or_is_empty_stops_before_anything_is_written(
        tmp_path, monkeypatch, fail, dump):
    machine = FakeMachine(tmp_path, monkeypatch, fail=fail, dump=dump)
    with pytest.raises(InstallError, match="could not be saved"):
        engine.prepare(write_request(tmp_path))
    assert not any(c[0] in ("blockdev", "mkfs.vfat", "mkfs.btrfs", "wipefs")
                   or c[:2] == ["sfdisk", "--wipe"] for c in machine.commands)


def test_another_disk_that_cannot_be_dumped_does_not_stop_the_installation(tmp_path, monkeypatch):
    # The Windows disk is write-protected; its table is a second copy only.
    FakeMachine(tmp_path, monkeypatch, fail={("sfdisk", "--dump", "/dev/nvme0n1"): "bad table"})
    engine.prepare(write_request(tmp_path))
    run_dir, = backups(tmp_path)
    assert (run_dir / "sdb.sfdisk").exists() and not (run_dir / "nvme0n1.sfdisk").exists()


def test_a_failure_after_the_first_write_says_where_the_backup_is_and_that_it_is_volatile(
        tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch, fail={("mkfs.btrfs",): "device is too small"})
    with pytest.raises(InstallError) as caught:
        engine.prepare(write_request(tmp_path))
    run_dir, = backups(tmp_path)
    message = str(caught.value)
    assert "device is too small" in message
    assert str(run_dir) in message and "memory" in message and "restarts" in message


def test_a_failure_before_the_first_write_does_not_talk_about_a_backup(tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch, fail={("blockdev", "--setro"): "Operation not permitted"})
    with pytest.raises(InstallError) as caught:
        engine.prepare(write_request(tmp_path))
    assert "memory" not in str(caught.value)


# --- erasing a disk whose ESP may boot a Windows on another disk ------------------

def windows_elsewhere(mounts):
    """Windows on sda; the target sdb is a Linux disk with an ESP of its own."""
    return inventory(windows_plain_disk("sda"), disk("sdb", 465, "usb", [
        part("sdb1", 1, "vfat", ESP),
        part("sdb2", 464, "ext4", LINUX),
    ], hotplug=True))


def test_the_esp_of_an_erased_disk_is_saved_before_the_disk_is_written(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, machine=windows_elsewhere)
    engine.prepare(write_request(tmp_path, confirmed_destroy_windows=True))
    run_dir, = backups(tmp_path)
    esp_mount = str(tmp_path / "state" / "esp-backup")
    mount, = machine.ran("mount", "-o", "ro", "/dev/sdb1")
    tar, = machine.ran("tar")
    umount, = machine.ran("umount", esp_mount)
    assert machine.commands[tar][-2] == str(run_dir / "esp-sdb1.tar")
    assert mount < tar < umount < machine.ran("sfdisk", "--wipe")[0]
    # Only the target's ESP is saved: the Windows disk is write-protected.
    assert machine.ran("mount", "-o", "ro", "/dev/sda1") == []


def test_prepare_refuses_to_erase_that_disk_without_the_windows_confirmation(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, machine=windows_elsewhere)
    with pytest.raises(InstallError, match="windows-boot-at-risk|Windows on another disk"):
        engine.prepare(write_request(tmp_path))
    assert machine.ran("sfdisk", "--wipe") == []


def test_an_esp_without_a_file_system_has_no_files_to_save(tmp_path, monkeypatch):
    def blank_esp(mounts):
        return inventory(windows_plain_disk("sda"), disk("sdb", 465, "usb", [
            part("sdb1", 1, None, ESP), part("sdb2", 464, "ext4", LINUX)], hotplug=True))
    machine = FakeMachine(tmp_path, monkeypatch, machine=blank_esp)
    engine.prepare(write_request(tmp_path, confirmed_destroy_windows=True))
    assert machine.ran("mount", "-o", "ro", "/dev/sdb1") == []


def test_prepare_refuses_free_space_on_an_mbr_disk_before_touching_anything(tmp_path, monkeypatch):
    from disks import mbr_linux_disk
    machine = FakeMachine(tmp_path, monkeypatch, machine=lambda mounts: inventory(mbr_linux_disk()))
    request = write_request(tmp_path, scenario="alongside", target_disk="/dev/sda")
    with pytest.raises(InstallError, match="table-not-gpt"):
        engine.prepare(request)
    assert not any(c[0] in ("blockdev", "umount", "sgdisk") or c[:2] == ["sfdisk", "--wipe"]
                   for c in machine.commands)


def test_prepare_refuses_a_stick_that_is_too_small_before_anything_is_written(tmp_path, monkeypatch):
    def small_stick(mounts):
        return inventory(windows_bitlocker_disk(), disk("sdb", 7.4, "usb", [
            part("sdb1", 7.4, "vfat", "0xc")], hotplug=True))
    machine = FakeMachine(tmp_path, monkeypatch, machine=small_stick)
    with pytest.raises(InstallError, match="target-too-small"):
        engine.prepare(write_request(tmp_path))
    assert not any(c[0] in ("blockdev", "umount", "mkfs.vfat", "mkfs.btrfs", "wipefs")
                   or c[:2] == ["sfdisk", "--wipe"] for c in machine.commands)
    assert not (tmp_path / "state" / "backup").exists()


# --- the drive that was confirmed is the drive that is written --------------------

def with_serial(serial):
    """The same USB disk, plugged in as another drive: model and size alike."""
    def machine(mounts):
        usb = disk("sdb", 465, "usb", [part("sdb1", 465, "exfat", MS_DATA)], hotplug=True)
        usb.update(serial=serial, model="Portable SSD")
        return inventory(windows_bitlocker_disk(), usb)
    return machine


def test_a_drive_that_took_the_place_of_the_confirmed_one_is_not_erased(tmp_path, monkeypatch):
    confirmed = with_serial("S3F5NX0T123456")(())
    identity = confirmed.disk("/dev/sdb").identity
    machine = FakeMachine(tmp_path, monkeypatch, machine=with_serial("ANOTHER-DRIVE-0000"))
    with pytest.raises(InstallError, match="target-changed"):
        engine.prepare(write_request(tmp_path, target_identity=identity))
    assert not any(c[0] in ("blockdev", "mkfs.vfat", "mkfs.btrfs", "wipefs", "umount")
                   or c[:2] == ["sfdisk", "--wipe"] for c in machine.commands)
    assert not (tmp_path / "state" / "backup").exists()


def test_the_confirmed_drive_is_written(tmp_path, monkeypatch):
    identity = with_serial("S3F5NX0T123456")(()).disk("/dev/sdb").identity
    machine = FakeMachine(tmp_path, monkeypatch, machine=with_serial("S3F5NX0T123456"))
    engine.prepare(write_request(tmp_path, target_identity=identity))
    assert machine.ran("sfdisk", "--wipe")


# --- a boot loader step that fails must not leave the firmware changed ------------

def internal_disk_next_to_windows(mounts):
    return inventory(windows_plain_disk("sda"), disk("sdb", 465, "sata", [
        part("sdb1", 1, "vfat", ESP),
        part("sdb2", 464, "ext4", LINUX),
    ]))


class FirmwareOfAWindowsPc:
    """efibootmgr on a machine that starts Windows, and a grub-install that
    does what the real one does: adds its entry and puts it first."""

    def __init__(self, machine, monkeypatch):
        self.entries = {"0001": "Windows Boot Manager"}
        self.order = ["0001"]
        self.inner = machine.run
        monkeypatch.setattr(engine, "run", self.run)

    def listing(self):
        return ("BootCurrent: 0001\nBootOrder: " + ",".join(self.order) + "\n"
                + "".join(f"Boot{number}* {label}\tHD(1,GPT,x)\n" for number, label in self.entries.items()))

    def run(self, argv, *, stdin=None, check=True):
        argv = [str(a) for a in argv]
        if argv[0] == "efibootmgr":
            self.inner(argv, stdin=stdin, check=check)         # recorded
            if "--create" in argv:
                self.entries["0003"] = argv[argv.index("--label") + 1]
                self.order.insert(0, "0003")
            elif "--delete-bootnum" in argv:
                number = argv[argv.index("--bootnum") + 1]
                self.entries.pop(number, None)
                if number in self.order:
                    self.order.remove(number)
            elif "--bootorder" in argv:
                self.order = argv[argv.index("--bootorder") + 1].split(",")
            return self.listing()
        return self.inner(argv, stdin=stdin, check=check)


def _ready_for_the_boot_loader(tmp_path):
    (tmp_path / "target" / "etc/default").mkdir(parents=True)


def test_a_failed_menu_file_takes_the_new_firmware_entry_out_again(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, machine=internal_disk_next_to_windows,
                          fail={("chroot", str(tmp_path / "target"), "grub-mkconfig"): "no kernel found"})
    firmware = FirmwareOfAWindowsPc(machine, monkeypatch)
    engine.prepare(write_request(tmp_path, scenario="whole-disk", confirmed_destroy_windows=True))
    _ready_for_the_boot_loader(tmp_path)
    with pytest.raises(InstallError) as caught:
        engine.bootloader()
    assert "no kernel found" in str(caught.value) and "removed again" in str(caught.value)
    assert firmware.entries == {"0001": "Windows Boot Manager"} and firmware.order == ["0001"]


def test_only_the_entry_the_installer_added_is_removed(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, machine=internal_disk_next_to_windows,
                          fail={("chroot", str(tmp_path / "target"), "grub-mkconfig"): "no kernel found"})
    firmware = FirmwareOfAWindowsPc(machine, monkeypatch)
    firmware.entries["0002"] = "oboro"                          # an earlier installation's entry
    firmware.order = ["0002", "0001"]
    engine.prepare(write_request(tmp_path, scenario="whole-disk", confirmed_destroy_windows=True))
    _ready_for_the_boot_loader(tmp_path)
    with pytest.raises(InstallError):
        engine.bootloader()
    assert set(firmware.entries) == {"0001", "0002"} and firmware.order == ["0002", "0001"]


def test_an_isolated_installation_has_no_firmware_entry_to_take_back(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch,
                          fail={("chroot", str(tmp_path / "target"), "grub-mkconfig"): "no kernel found"})
    FirmwareOfAWindowsPc(machine, monkeypatch)
    engine.prepare(write_request(tmp_path))
    _ready_for_the_boot_loader(tmp_path)
    with pytest.raises(InstallError, match="no kernel found") as caught:
        engine.bootloader()
    assert "removed again" not in str(caught.value)
    assert machine.ran("efibootmgr", "--delete-bootnum") == []


# --- a failed final check names the backup that can still be reached --------------

def test_a_failed_safety_check_names_the_backup_in_memory_and_not_the_unmounted_target(
        tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch)
    state = engine.prepare(write_request(tmp_path))
    run_dir, = backups(tmp_path)
    state["protected"]["/dev/nvme0n1p3"] = {"start": 1, "size": 2, "type": "x", "uuid": "y"}
    engine.save_state(state)
    engine.LOG_FILE.write_text("log\n")                 # the real run() writes it; the fake does not
    with pytest.raises(InstallError) as caught:
        engine.finish()
    message = str(caught.value)
    assert "safety check failed" in message and "/dev/nvme0n1p3 changed" in message
    assert str(run_dir) in message and "memory" in message and "restarts" in message
    assert str(tmp_path / "target") not in message              # unmounted: nothing to find there
    assert "/var/lib/oboro-installer/backup of the installed system" in message


def test_a_second_copy_is_only_promised_when_it_was_made(tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch)
    state = engine.prepare(write_request(tmp_path))
    state["protected"]["/dev/nvme0n1p3"] = {"start": 1, "size": 2, "type": "x", "uuid": "y"}
    engine.save_state(state)                              # no log file: the copying fails
    with pytest.raises(InstallError) as caught:
        engine.finish()
    assert "memory" in str(caught.value) and "installed system" not in str(caught.value)


def test_the_identity_of_the_confirmed_drive_travels_in_the_request():
    raw = {"scenario": "isolated", "target_disk": "/dev/sdb", "target_identity": "a|b|c|1"}
    assert engine.request_from_raw(raw, engine.Firmware.UEFI).target_identity == "a|b|c|1"
    del raw["target_identity"]
    assert engine.request_from_raw(raw, engine.Firmware.UEFI).target_identity is None


# --- Secure Boot: the key is enrolled at the next start, never by the installer --

SECUREBOOT_VAR = "SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c"


def test_secure_boot_is_read_from_the_firmware_variable(tmp_path):
    (tmp_path / SECUREBOOT_VAR).write_bytes(b"\x06\x00\x00\x00\x01")
    assert engine.secure_boot_enabled(tmp_path)
    (tmp_path / SECUREBOOT_VAR).write_bytes(b"\x06\x00\x00\x00\x00")
    assert not engine.secure_boot_enabled(tmp_path)
    (tmp_path / SECUREBOOT_VAR).unlink()
    assert not engine.secure_boot_enabled(tmp_path)


def test_secure_boot_with_shim_told_to_check_nothing_is_as_good_as_off(tmp_path):
    (tmp_path / SECUREBOOT_VAR).write_bytes(b"\x06\x00\x00\x00\x01")
    # mokutil --disable-validation: shim mirrors MokSBState into MokSBStateRT.
    (tmp_path / "MokSBStateRT-605dab50-e046-4300-abb6-3dd810dd8b23").write_bytes(b"\x06\x00\x00\x00\x01")
    assert not engine.secure_boot_enabled(tmp_path)


def test_the_enrolment_code_is_digits_only():
    # MokManager reads the keyboard through the firmware: US layout only.
    codes = {engine.new_enrol_code() for _ in range(50)}
    assert all(len(c) == engine.ENROL_CODE_DIGITS and c.isdigit() for c in codes)
    assert len(codes) > 40


class Mokutil:
    """mokutil --import: notes the hash it was given while the file exists."""

    def __init__(self, machine, monkeypatch, fail=False):
        self.hashes: list[str] = []
        self.fail = fail
        self.inner = engine.run          # the firmware's, which records into the machine
        monkeypatch.setattr(engine, "run", self.run)

    def run(self, argv, *, stdin=None, check=True):
        argv = [str(a) for a in argv]
        if argv[:2] == ["mokutil", "--import"]:
            self.inner(argv, stdin=stdin, check=check)
            if self.fail:
                raise InstallError("mokutil failed (255): Failed to enroll new keys")
            self.hashes.append(Path(argv[argv.index("--hash-file") + 1]).read_text().strip())
            return ""
        return self.inner(argv, stdin=stdin, check=check)


def _boot_loader_with(tmp_path, monkeypatch, *, secure_boot, scenario, fail=False):
    machine = FakeMachine(tmp_path, monkeypatch, machine=internal_disk_next_to_windows)
    firmware = FirmwareOfAWindowsPc(machine, monkeypatch)
    mokutil = Mokutil(machine, monkeypatch, fail=fail)
    monkeypatch.setattr(engine, "secure_boot_enabled", lambda efivars=None: secure_boot)
    engine.prepare(write_request(tmp_path, scenario=scenario, confirmed_destroy_windows=True))
    _ready_for_the_boot_loader(tmp_path)
    return machine, firmware, mokutil, engine.bootloader()


def test_with_secure_boot_on_the_key_waits_for_the_person_at_the_next_start(tmp_path, monkeypatch):
    machine, firmware, mokutil, state = _boot_loader_with(
        tmp_path, monkeypatch, secure_boot=True, scenario="whole-disk")
    code = state["secure_boot"]["code"]
    assert state["secure_boot"]["enrolment"] == "queued" and code.isdigit()
    # mokutil got the code's hash, SHA-512 crypt, which MokManager can check...
    hashed, = mokutil.hashes
    assert hashed.startswith("$6$") and system.password_matches(code, hashed)
    # ...and neither the hash nor the code stayed anywhere.
    assert not (tmp_path / "state" / "mok-password").exists()
    assert code not in (tmp_path / "state" / "state.json").read_text()
    assert code not in " ".join(" ".join(c) for c in machine.commands)


def test_the_boot_entry_starts_shim_and_comes_first(tmp_path, monkeypatch):
    machine, firmware, _, _ = _boot_loader_with(tmp_path, monkeypatch, secure_boot=True,
                                                 scenario="whole-disk")
    create, = [c for c in machine.commands if c[:2] == ["efibootmgr", "--create"]]
    assert create[create.index("--loader") + 1] == "\\EFI\\oboro\\shimx64.efi"
    assert create[create.index("--disk") + 1] == "/dev/sdb" and create[create.index("--part") + 1] == "1"
    assert firmware.order[0] == "0003" and firmware.entries["0003"] == "oboro"
    # The menu file is written after the entry exists, the key requested after both.
    assert machine.ran("efibootmgr", "--create")[0] < machine.ran("chroot", str(tmp_path / "target"),
                                                                    "grub-mkconfig")[0]


def test_with_secure_boot_off_nothing_is_asked_of_the_firmware_but_the_entry(tmp_path, monkeypatch):
    machine, _, mokutil, state = _boot_loader_with(tmp_path, monkeypatch, secure_boot=False,
                                                   scenario="whole-disk")
    assert mokutil.hashes == [] and machine.ran("mokutil") == []
    assert state["secure_boot"]["enabled"] is False and state["secure_boot"]["enrolment"] == "none"
    assert state["secure_boot"]["key_file"] == "EFI/oboro/ENROLL_THIS_KEY_IN_MOKMANAGER.cer"


def test_an_isolated_disk_asks_this_computer_for_its_key_and_writes_no_boot_entry(tmp_path, monkeypatch):
    # As for an internal disk: MokManager shows the key at the next start and
    # wants the code, nobody has to find it on a disk. The request is the one
    # firmware variable written; efivars are writable for that call only.
    machine, firmware, mokutil, state = _boot_loader_with(tmp_path, monkeypatch, secure_boot=True,
                                                          scenario="isolated")
    assert machine.ran("efibootmgr", "--create") == [] and firmware.order == ["0001"]
    assert state["secure_boot"]["enrolment"] == "queued" and state["secure_boot"]["code"].isdigit()
    assert len(mokutil.hashes) == 1
    rw, = machine.ran("mount", "-o", "remount,rw", str(engine.EFIVARS))
    ro = machine.ran("mount", "-o", "remount,ro", str(engine.EFIVARS))
    imported, = machine.ran("mokutil", "--import")
    assert rw < imported < ro[-1]
    # Other computers enrol it from the top of the disk's ESP.
    assert state["secure_boot"]["key_file"] == "ENROLL_THIS_KEY_IN_MOKMANAGER.cer"
    install = [c for c in machine.commands if "/usr/libexec/distro/secureboot" in c][0]
    assert "--removable" in install


def test_an_isolated_disk_with_secure_boot_off_asks_nothing_of_the_firmware(tmp_path, monkeypatch):
    machine, firmware, mokutil, state = _boot_loader_with(tmp_path, monkeypatch, secure_boot=False,
                                                          scenario="isolated")
    assert machine.ran("mokutil") == [] and machine.ran("efibootmgr", "--create") == []
    assert not machine.ran("mount", "-o", "remount,rw", str(engine.EFIVARS))
    assert state["secure_boot"]["enrolment"] == "from-disk" and "code" not in state["secure_boot"]


def test_an_external_disk_gets_an_esp_label_of_its_own(tmp_path, monkeypatch):
    # MokManager lists ESPs by label: an external Oboro OS beside an internal
    # one must not show up under the same name.
    machine = FakeMachine(tmp_path, monkeypatch)
    engine.prepare(write_request(tmp_path))
    mkfs, = [c for c in machine.commands if c[0] == "mkfs.vfat"]
    assert mkfs[mkfs.index("-n") + 1] == engine.ESP_LABEL_EXTERNAL == "OBORO_EXT"
    machine = FakeMachine(tmp_path, monkeypatch, machine=internal_disk_next_to_windows)
    engine.prepare(write_request(tmp_path, scenario="whole-disk", confirmed_destroy_windows=True))
    mkfs, = [c for c in machine.commands if c[0] == "mkfs.vfat"]
    assert mkfs[mkfs.index("-n") + 1] == "OBORO_EFI"


def test_a_refused_enrolment_request_leaves_the_key_to_be_enrolled_from_disk(tmp_path, monkeypatch):
    _, _, _, state = _boot_loader_with(tmp_path, monkeypatch, secure_boot=True, scenario="whole-disk",
                                       fail=True)
    assert state["secure_boot"]["enrolment"] == "from-disk" and "code" not in state["secure_boot"]


def test_only_duplicates_of_the_new_entry_are_tidied_up():
    listing = (
        "BootCurrent: 0001\nBootOrder: 0005,0001,0002,0003\n"
        "Boot0001* Windows Boot Manager\tHD(1,GPT,aaaa,0x800,0x32000)/\\EFI\\Microsoft\\Boot\\bootmgfw.efi\n"
        "Boot0002* oboro\tHD(1,GPT,AAAA,0x800,0x32000)/\\EFI\\oboro\\shimx64.efi\n"
        "Boot0003* oboro\tHD(1,GPT,bbbb,0x800,0x32000)/\\EFI\\oboro\\shimx64.efi\n"
        "Boot0004* oboro\tHD(1,GPT,aaaa,0x800,0x32000)/\\EFI\\oboro\\grubx64.efi\n"
        "Boot0005* oboro\tHD(1,GPT,aaaa,0x800,0x32000)/\\EFI\\oboro\\shimx64.efi\n"
    )
    # 0005 is the new one (first in the order); 0002 starts the same file on the
    # same ESP; 0003 is another disk's, 0004 another file, 0001 Windows.
    assert engine.duplicate_entries(listing, ["0005", "0001", "0002", "0003"], "aaaa",
                                    "\\EFI\\oboro\\shimx64.efi") == ["0002"]


def test_fingerprints_of_openssl_and_mokutil_compare():
    assert engine.fingerprint("sha1 Fingerprint=AB:CD:01") == engine.fingerprint("SHA1 Fingerprint: ab:cd:01")


# --- an encrypted system ---------------------------------------------------------

PASSPHRASE = "Geheim-Platte-42"


class Stdin:
    """Notes what each command got on its standard input."""

    def __init__(self, monkeypatch):
        self.fed: list[tuple[list[str], str | None]] = []
        self.inner = engine.run
        monkeypatch.setattr(engine, "run", self.run)

    def run(self, argv, *, stdin=None, check=True):
        self.fed.append(([str(a) for a in argv], stdin))
        return self.inner(argv, stdin=stdin, check=check)


def _labels_on_sdb(monkeypatch):
    def find(disk_path, label):
        return {"esp": "/dev/sdb1", "boot": "/dev/sdb2", "root": "/dev/sdb3"}[label.split("-")[1]]
    monkeypatch.setattr(engine, "_find_by_label", find)


def test_the_disk_password_reaches_cryptsetup_on_its_standard_input_only(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch)
    _labels_on_sdb(monkeypatch)
    stdin = Stdin(monkeypatch)
    state = engine.prepare(write_request(tmp_path, encrypt=True), passphrase=PASSPHRASE)
    fed = {" ".join(argv[:2]): text for argv, text in stdin.fed if argv[0] == "cryptsetup"}
    assert fed == {"cryptsetup luksFormat": PASSPHRASE, "cryptsetup open": PASSPHRASE}
    assert all(PASSPHRASE not in " ".join(c) for c in machine.commands)
    assert PASSPHRASE not in (tmp_path / "state" / "state.json").read_text()
    assert state["encrypt"] and state["root_device"] == "/dev/sdb3" and state["boot_device"] == "/dev/sdb2"


def test_an_encrypted_root_gets_btrfs_inside_and_boot_beside_it(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch)
    _labels_on_sdb(monkeypatch)
    engine.prepare(write_request(tmp_path, encrypt=True), passphrase=PASSPHRASE)
    luks = machine.ran("cryptsetup", "luksFormat")[0]
    assert "--type" in machine.commands[luks] and "luks2" in machine.commands[luks]
    assert machine.commands[luks][-1] == "/dev/sdb3"
    mkfs, = [c for c in machine.commands if c[0] == "mkfs.btrfs"]
    assert mkfs[-1] == "/dev/mapper/oboro-root"
    assert machine.ran("mkfs.ext4") and machine.commands[machine.ran("mkfs.ext4")[0]][-1] == "/dev/sdb2"
    # /boot is mounted before the ESP that lives inside it.
    target = str(tmp_path / "target")
    boot = machine.ran("mount", "/dev/sdb2", target + "/boot")[0]
    esp = machine.ran("mount", "-o", "umask=0077", "/dev/sdb1", target + "/boot/efi")[0]
    assert boot < esp


def test_an_encrypted_installation_needs_its_password(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch)
    with pytest.raises(InstallError, match="password for the disk"):
        engine.prepare(write_request(tmp_path, encrypt=True))
    assert machine.ran("blockdev", "--setro") == [] and machine.ran("sfdisk", "--wipe") == []


def test_an_unencrypted_installation_opens_nothing(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch)
    state = engine.prepare(write_request(tmp_path))
    assert machine.ran("cryptsetup") == [] and not state.get("luks_uuid")


def test_the_encrypted_system_is_opened_at_every_start_with_its_keyboard(tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch)
    _labels_on_sdb(monkeypatch)
    monkeypatch.setattr(engine, "secure_boot_enabled", lambda efivars=None: False)
    engine.prepare(write_request(tmp_path, encrypt=True), passphrase=PASSPHRASE)
    _ready_for_the_boot_loader(tmp_path)
    (tmp_path / "target/etc/default").mkdir(parents=True, exist_ok=True)
    engine.bootloader(console_keymap="de-latin1-nodeadkeys")
    target = tmp_path / "target"
    uuid = "3F2A-91C4"                                   # what the fake blkid says
    assert f"oboro-root  UUID={uuid}  none  luks,discard" in (target / "etc/crypttab").read_text()
    fstab = (target / "etc/fstab").read_text()
    # /boot is not encrypted: nothing there is setuid, a device or run.
    assert f"UUID={uuid}  /boot  ext4  nosuid,nodev,noexec  0 2\n" in fstab
    assert engine.boot_mount_problem(fstab) is None
    assert fstab.index("/boot ") < fstab.index("/boot/efi")
    grub = (target / "etc/default/grub").read_text()
    assert (f'GRUB_CMDLINE_LINUX="rd.luks.name={uuid}=oboro-root rd.luks.options=discard '
            'rd.vconsole.keymap=de-latin1-nodeadkeys systemd.gpt_auto=0 rd.systemd.gpt_auto=0"') in grub
    # / and /home come from the opened volume, never from a UUID.
    assert "/dev/mapper/oboro-root  /      btrfs" in fstab and "/dev/mapper/oboro-root  /home  btrfs" in fstab
    # On UEFI it starts from signed kernel images, with or without the TPM: the
    # command line and the initramfs are no longer on the unencrypted /boot.
    if engine.load_state()["firmware"] == "uefi":
        cmdline = (target / engine.KERNEL_CMDLINE).read_text().split()
        assert cmdline[0] == "root=/dev/mapper/oboro-root" and "rd.shell=0" in cmdline
        # Never a hibernation image, never a swap partition found by its type.
        assert {"noresume", "systemd.gpt_auto=0", "rd.systemd.gpt_auto=0"} <= set(cmdline)
        assert set(engine.START_SCREEN) <= set(cmdline)
        # Secure Boot is off here: no lockdown (the key may never be enrolled,
        # and the kernel would refuse the modules signed with it).
        assert "lockdown=integrity" not in cmdline
        assert engine.load_state()["uki"] is True
        assert "--uki" in engine.load_state()["bootloader"]["argv"]


def test_an_unencrypted_system_has_no_crypttab(tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch)
    monkeypatch.setattr(engine, "secure_boot_enabled", lambda efivars=None: False)
    engine.prepare(write_request(tmp_path))
    _ready_for_the_boot_loader(tmp_path)
    engine.bootloader()
    assert not (tmp_path / "target/etc/crypttab").exists()
    # No partition is used for its type alone: another system's swap would be.
    grub = (tmp_path / "target/etc/default/grub").read_text()
    assert 'GRUB_CMDLINE_LINUX="systemd.gpt_auto=0 rd.systemd.gpt_auto=0"' in grub
    # Quiet, with the start screen, and the boot menu's picture left on the
    # screen until then (not for the recovery entries, which show everything).
    assert 'GRUB_CMDLINE_LINUX_DEFAULT="quiet splash loglevel=3 video=efifb:nobgrt"' in grub


def test_an_encrypted_system_replaces_a_partition_with_two_in_its_place(tmp_path, monkeypatch):
    def machine(mounts):
        return inventory(windows_plain_disk("sda"), disk("sdb", 465, "sata", [
            part("sdb1", 1, "vfat", ESP), part("sdb2", 464, "ext4", LINUX)]))
    fake = FakeMachine(tmp_path, monkeypatch, machine=machine)
    _labels_on_sdb(monkeypatch)
    inner = engine.run

    def run(argv, *, stdin=None, check=True):
        argv = [str(a) for a in argv]
        if argv[:2] == ["sfdisk", "--json"] and argv[2] == "/dev/sdb":
            fake.commands.append(argv)
            return json.dumps({"partitiontable": {"label": "gpt", "partitions": [
                {"node": "/dev/sdb1", "start": 2048, "size": 2097152, "type": "x", "uuid": "a"},
                {"node": "/dev/sdb2", "start": 2099200, "size": 973000000, "type": "y", "uuid": "b"}]}})
        return inner(argv, stdin=stdin, check=check)

    monkeypatch.setattr(engine, "run", run)
    state = engine.prepare(write_request(tmp_path, scenario="alongside", root_partition="/dev/sdb2",
                                         confirmed_erase_of=None, encrypt=True), passphrase=PASSPHRASE)
    sgdisk, = [c for c in fake.commands if c[0] == "sgdisk"]
    assert "--delete=2" in sgdisk and "--new=2:2099200:" + str(2099200 + 4194304 - 1) in sgdisk
    assert f"--new=0:{2099200 + 4194304}:{2099200 + 973000000 - 1}" in sgdisk
    # The partition given up is not one that must stay as it was.
    assert "/dev/sdb2" not in state["protected"] and "/dev/sdb1" in state["protected"]


# --- making room by shrinking a partition -------------------------------------------

from oboro_installer import shrink as shrinking  # noqa: E402

GIB = 1024**3
NTFS_START, NTFS_SECTORS = 239616, 400 * GIB // 512
NTFS_INFO = "You might resize at {} bytes or 1 MB (freeing 1 MB).\n"


class ShrinkMachine:
    """sfdisk --json and the file system tools of a disk with Windows on NTFS."""

    def __init__(self, tmp_path, monkeypatch, used=120 * GIB, ntfs_info=None):
        def machine(mounts):
            return inventory(windows_plain_disk("sda"))
        self.fake = FakeMachine(tmp_path, monkeypatch, machine=machine)
        self.read: list[list[str]] = []
        self.info = ntfs_info or NTFS_INFO.format(used)
        inner = engine.run

        def run(argv, *, stdin=None, check=True):
            argv = [str(a) for a in argv]
            if argv[:2] == ["sfdisk", "--json"] and argv[2] == "/dev/sda":
                self.fake.commands.append(argv)
                return json.dumps({"partitiontable": {"label": "gpt", "partitions": [
                    {"node": "/dev/sda1", "start": 2048, "size": 204800, "type": "esp", "uuid": "a"},
                    {"node": "/dev/sda2", "start": 206848, "size": 32768, "type": "msr", "uuid": "b"},
                    {"node": "/dev/sda3", "start": NTFS_START, "size": NTFS_SECTORS, "type": "ms",
                     "uuid": "c"}]}})
            return inner(argv, stdin=stdin, check=check)

        def output_of(argv):
            argv = [str(a) for a in argv]
            self.read.append(argv)
            self.fake.commands.append(argv)
            if argv[0] == "ntfsresize":
                return 0, self.info
            return 0, ""

        monkeypatch.setattr(engine, "run", run)
        monkeypatch.setattr(engine, "output_of", output_of)
        monkeypatch.setattr(engine, "_find_by_label",
                            lambda disk, label: "/dev/sda4" if "root" in label else "/dev/sda5")


def _shrink_request(tmp_path, share=200 * GIB, **more):
    return write_request(tmp_path, scenario="alongside", target_disk="/dev/sda", confirmed_erase_of=None,
                         shrink_partition="/dev/sda3", oboro_size=share, **more)


def test_shrinking_reads_first_then_shrinks_the_file_system_then_the_partition(tmp_path, monkeypatch):
    machine = ShrinkMachine(tmp_path, monkeypatch)
    state = engine.prepare(_shrink_request(tmp_path))
    commands = [" ".join(c) for c in machine.fake.commands]
    dry = next(i for i, c in enumerate(commands) if "ntfsresize --no-action" in c)
    real = next(i for i, c in enumerate(commands) if c.startswith("ntfsresize --force"))
    table = next(i for i, c in enumerate(commands) if c.startswith("sfdisk --no-reread"))
    new = next(i for i, c in enumerate(commands) if c.startswith("sgdisk"))
    assert dry < real < table < new
    new_size = NTFS_SECTORS * 512 - 200 * GIB
    assert f"--size {new_size}" in commands[real]
    assert state["shrunk"]["/dev/sda3"]["size"] == new_size // 512
    assert state["shrunk"]["/dev/sda3"]["start"] == NTFS_START
    assert "/dev/sda3" not in state["protected"] and "/dev/sda1" in state["protected"]


def test_a_hibernated_windows_is_not_shrunk(tmp_path, monkeypatch):
    machine = ShrinkMachine(tmp_path, monkeypatch, ntfs_info="Windows is hibernated, refused to mount.\n")
    with pytest.raises(InstallError, match="windows-hibernated"):
        engine.prepare(_shrink_request(tmp_path))
    assert not any(c[0] in ("sfdisk", "sgdisk") and "--no-reread" in c for c in machine.fake.commands)
    assert not any(c[:2] == ["ntfsresize", "--force"] for c in machine.fake.commands)
    assert machine.fake.ran("blockdev", "--setro") == []


def test_a_share_beyond_what_windows_needs_to_keep_is_refused(tmp_path, monkeypatch):
    ShrinkMachine(tmp_path, monkeypatch, used=300 * GIB)
    with pytest.raises(InstallError, match="does not fit"):
        engine.prepare(_shrink_request(tmp_path, share=200 * GIB))


def test_the_check_at_the_end_wants_the_partition_exactly_as_planned(tmp_path, monkeypatch):
    machine = ShrinkMachine(tmp_path, monkeypatch)
    state = engine.prepare(_shrink_request(tmp_path))
    state["shrunk"]["/dev/sda3"]["size"] += 1               # what the table will not say
    engine.save_state(state)
    engine.LOG_FILE.write_text("log\n")
    with pytest.raises(InstallError, match="what it was to be shrunk to"):
        engine.finish()
    assert machine


# --- an external disk next to what is on it, a size of the user's own -------------

def exfat_with_free_space(mounts):
    """A USB SSD: exFAT in front, 400 GB unallocated behind it."""
    return inventory(windows_bitlocker_disk(), disk("sdb", 1863, "usb", [
        part("sdb1", 1490, "exfat", MS_DATA, mountpoints=mounts or None)], hotplug=True))


FREE_BEHIND_EXFAT = (3124758528, 3907029134, 400522550784)


def _new_partitions_behind_sdb1(monkeypatch):
    def find(disk_path, label):
        return {"esp": "/dev/sdb2", "boot": "/dev/sdb3", "root": "/dev/sdb4"}[label.split("-")[1]]
    monkeypatch.setattr(engine, "_find_by_label", find)


def test_a_size_of_its_own_on_an_erased_disk_reaches_the_partition_table(tmp_path, monkeypatch):
    FakeMachine(tmp_path, monkeypatch)
    stdin = Stdin(monkeypatch)
    engine.prepare(write_request(tmp_path, oboro_size=100 * GIB))
    (argv, script), = [(a, s) for a, s in stdin.fed if a[:2] == ["sfdisk", "--wipe"]]
    assert script.splitlines()[-1].startswith(f"size={100 * 1024 - 1024}MiB, type=4F68BCE3")


def test_a_size_is_never_taken_for_a_partition_that_is_replaced(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch)
    request = write_request(tmp_path, scenario="isolated-alongside", root_partition="/dev/sdb1",
                            confirmed_erase_of=None, oboro_size=100 * GIB)
    with pytest.raises(InstallError, match="used whole"):
        engine.prepare(request)
    assert machine.ran("blockdev", "--setro") == []


@pytest.mark.parametrize("size", ["100", True, 1.5])
def test_a_size_that_is_not_a_number_of_bytes_is_refused(tmp_path, monkeypatch, size):
    machine = FakeMachine(tmp_path, monkeypatch)
    with pytest.raises(InstallError, match="not a number of bytes"):
        engine.prepare(write_request(tmp_path, oboro_size=size))
    assert machine.ran("sfdisk", "--wipe") == []


def test_an_external_disk_keeps_its_exfat_and_gets_part_of_the_free_space(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, mounts=[USER_MOUNT], machine=exfat_with_free_space)
    _new_partitions_behind_sdb1(monkeypatch)
    monkeypatch.setattr(engine, "largest_free_region", lambda disk_path: FREE_BEHIND_EXFAT)
    state = engine.prepare(write_request(tmp_path, scenario="isolated-alongside", confirmed_erase_of=None,
                                         oboro_size=200 * GIB))
    sgdisk, = [c for c in machine.commands if c[0] == "sgdisk"]
    first = FREE_BEHIND_EXFAT[0]
    esp_end = first + 1024 * 2048 - 1
    assert f"--new=0:{first}:{esp_end}" in sgdisk
    assert f"--new=0:{esp_end + 1}:{first + 200 * GIB // 512 - 1}" in sgdisk
    assert machine.ran("sfdisk", "--wipe") == []
    # The exFAT partition is write-protected, the firmware's variables are
    # locked, and the desktop's mount is undone first.
    assert "/dev/sdb1" in state["readonly_devices"]
    assert state["lock_firmware_variables"] is True
    assert machine.ran("umount", USER_MOUNT)[0] < machine.ran("blockdev", "--setro")[0]
    assert machine.commands[machine.ran("mkfs.vfat")[0]][-1] == "/dev/sdb2"


def _esp_holding(tmp_path, *files):
    """What the ESP of the external disk holds once it is mounted to be checked."""
    for name in files:
        path = tmp_path / "state" / "esp-check" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")


def _external_with_esp(mounts):
    return inventory(windows_bitlocker_disk(), disk("sdb", 465, "usb", [
        part("sdb1", 0.25, "vfat", ESP), part("sdb2", 200, "ext4", LINUX),
        part("sdb3", 264, "exfat", MS_DATA)], hotplug=True))


def test_an_esp_whose_fallback_starts_another_system_is_never_overwritten(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, machine=_external_with_esp)
    _esp_holding(tmp_path, "EFI/BOOT/BOOTX64.EFI")
    request = write_request(tmp_path, scenario="isolated-alongside", root_partition="/dev/sdb2",
                            confirmed_erase_of=None)
    with pytest.raises(InstallError, match="esp-fallback-taken"):
        engine.prepare(request)
    assert machine.ran("mount", "-o", "ro", "/dev/sdb1")
    assert not any(c[0] in ("blockdev", "mkfs.btrfs", "mkfs.vfat", "wipefs", "sgdisk")
                   for c in machine.commands)


def test_an_esp_that_an_external_oboro_os_set_up_may_be_used_again(tmp_path, monkeypatch):
    machine = FakeMachine(tmp_path, monkeypatch, machine=_external_with_esp)
    _esp_holding(tmp_path, "EFI/BOOT/BOOTX64.EFI", engine.ENROL_FILE)
    state = engine.prepare(write_request(tmp_path, scenario="isolated-alongside", root_partition="/dev/sdb2",
                                         confirmed_erase_of=None))
    assert state["root_device"] == "/dev/sdb2" and state["esp_device"] == "/dev/sdb1"
    assert machine.ran("mkfs.vfat") == []                    # the ESP is kept, not formatted
    assert "/dev/sdb3" in state["readonly_devices"] and "/dev/sdb2" not in state["readonly_devices"]


def test_a_boot_partition_mounted_with_setuid_or_devices_is_a_problem():
    """Whoever has the switched-off computer writes the unencrypted /boot: a
    setuid program or a device node there must not work once the system runs."""
    line = "UUID=3F2A-91C4  /boot  ext4  {}  0 2\n"
    efi = "UUID=1234-ABCD  /boot/efi  vfat  umask=0077  0 2\n"
    assert engine.boot_mount_problem(line.format("nosuid,nodev,noexec") + efi) is None
    assert engine.boot_mount_problem(line.format("defaults,noexec,nodev,nosuid,noatime")) is None
    assert engine.boot_mount_problem(line.format("defaults") + efi) == \
        "/etc/fstab mounts /boot without nosuid, nodev, noexec"
    assert engine.boot_mount_problem(line.format("nosuid,noexec")) == "/etc/fstab mounts /boot without nodev"
    # "nosuidx" is not nosuid, and a comment is not a line.
    assert "nosuid" in engine.boot_mount_problem(line.format("nosuidx,nodev,noexec"))
    assert engine.boot_mount_problem("# " + line.format("nosuid,nodev,noexec") + efi) == \
        "/etc/fstab does not mount /boot"
