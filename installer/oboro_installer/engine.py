"""Carries out the disk side of an installation.

The order is fixed and every stage re-checks the rules in ``diskguard``:

    prepare      check the request, back up, write-block everything that must
                 survive, partition, format, mount the target
    mount_api    make the target usable as a chroot (after the system is copied)
    extras       add optional software from the installation medium
    bootloader   write fstab, install the boot chain (shim and a signed GRUB
                 on UEFI), add the boot entry, ask shim to enrol this
                 computer's key, configure GRUB
    finish       unmount, verify that protected partitions and firmware boot
                 entries are what they were, remove the write blocks

``abort`` unmounts and unlocks after a failure at any point.

Nothing here decides *whether* something may be written; that is diskguard's
job. This module only refuses to continue when diskguard says no.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from diskguard import (
    Firmware,
    InstallRequest,
    Inventory,
    Scenario,
    check_operations,
    evaluate,
    lock_commands,
    plan_grub_install,
    protection_plan,
    scan,
    unlock_commands,
)
from diskguard.policy import ProtectionPlan

from .layout import MIN_ROOT_BYTES, BOOT_SIZE_MIB, ESP_SIZE_MIB, Labels, Layout, Shrink, plan_layout
from . import shrink as shrinking
from .system import hash_password

STATE_DIR = Path("/run/oboro-installer")
REQUEST_FILE = STATE_DIR / "request.json"
STATE_FILE = STATE_DIR / "state.json"
LOG_FILE = STATE_DIR / "install.log"
TARGET = Path("/mnt/oboro-target")
# Optional software as binary packages, on the installation medium beside the
# live system. See build/build-extras.sh.
EXTRAS_SOURCE = Path("/run/initramfs/live/oboro-extras")
BOOTLOADER_ID = "oboro"
BTRFS_OPTIONS = "noatime,compress=zstd:1"
# The /boot partition of an encrypted system is not encrypted: whoever has the
# switched-off computer can write a file system of their own making there,
# with a program that is setuid root in it, or a device node everyone may open
# for the opened volume. Mounted with these, neither is one: nothing on /boot
# gives an account rights, and nothing is run from there (GRUB and the
# firmware read it; the system only keeps files on it).
BOOT_OPTIONS = ("nosuid", "nodev", "noexec")
# The opened LUKS volume of an encrypted system: /dev/mapper/oboro-root, at
# installation and at every start (rd.luks.name, /etc/crypttab).
CRYPT_NAME = "oboro-root"
# Unlocking the encrypted system with the TPM ("tpm_unlock" in the request).
# The TPM itself: a TPM 2.0 that the kernel offers through its resource manager.
TPM_SYSFS = Path("/sys/class/tpm/tpm0")
TPM_DEVICE = Path("/dev/tpmrm0")
# A second key of the volume, kept inside the encrypted system, for the first
# start to bind the volume to the TPM without the password (and to bind it
# again after the firmware's keys change): /usr/libexec/distro/tpm-seal. It is
# kept in memory until the target is there to hold it.
TPM_KEY = Path("etc/oboro/luks/tpm-enrol.key")
TPM_KEY_STAGE = STATE_DIR / "tpm-enrol.key"
# An encrypted system on UEFI starts from unified kernel images: kernel,
# initramfs and this command line in one file, signed as a whole, with a
# signature for the value PCR 11 has while its initramfs runs (made by the
# secureboot tool with the key below; on a system the TPM opens, tpm-seal
# binds the disk to that key). The initramfs and the command line cannot be
# changed on the unencrypted /boot then, neither to give the TPM's key to
# someone else's code nor to catch the password as it is typed.
KERNEL_CMDLINE = Path("etc/kernel/cmdline")
UKI_DIR = Path("boot/oboro-uki")
# The initramfs the images are made with, inside the encrypted system: the
# secureboot tool never takes one from /boot. The installer puts the one it
# has just unpacked there.
UKI_STORE = Path("var/lib/oboro-uki")
# The root, at every start: the opened volume itself, never a file system
# found by its UUID. That UUID is on the unencrypted /boot for anyone to read,
# and a stick with a file system of that UUID would otherwise be taken for
# the root once the volume is open.
CRYPT_ROOT = f"/dev/mapper/{CRYPT_NAME}"
PCR_PUBLIC_KEY = Path("etc/oboro/secureboot/tpm2-pcr-public.pem")
PCR_PRIVATE_KEY = Path("etc/oboro/secureboot/tpm2-pcr-private.pem")
# The second key, for every phase of the start: systemd seals its own secrets
# to it (the images name it), never the disk.
PCR_SYSTEM_PUBLIC_KEY = Path("etc/oboro/secureboot/tpm2-pcr-system-public.pem")
PCR_SYSTEM_PRIVATE_KEY = Path("etc/oboro/secureboot/tpm2-pcr-system-private.pem")
# What the initramfs does when it cannot go on: start again, never a shell.
# A shell there would run while the TPM still gives the key out.
INITRAMFS_LOCKDOWN = ("rd.shell=0", "rd.emergency=reboot")
# Never resume from a hibernation image. The initramfs of a kernel image would
# otherwise take one from any swap that the firmware variable HibernateLocation
# names, on a USB stick too, and the code in it would run while PCR 11 still
# has the value the TPM gives the key out for. Oboro OS does not hibernate.
NO_RESUME = "noresume"
# No partition is used because of its type alone: systemd-gpt-auto-generator
# would switch on any Linux swap partition on the system's disk (another
# system's, or one added to the free space) and write the memory of the
# encrypted system there in the clear. What the system mounts is in fstab.
NO_GPT_AUTO = ("systemd.gpt_auto=0", "rd.systemd.gpt_auto=0")
# With Secure Boot on, the kernel locks itself down: no module without a
# signature it trusts, no hibernation, no /dev/mem and no unsigned kexec.
# Modules built apart from the kernel (NVIDIA's) are signed with this
# computer's key, which the kernel trusts through shim's list (its .machine
# keyring). Without Secure Boot anything can be started anyway, and the key
# may never have been enrolled: the lockdown is left out there.
KERNEL_LOCKDOWN = ("lockdown=integrity", "module.sig_enforce=1")
# The start shows what it starts: systemd's lines, one for every service and
# every device it waits for, from the moment the kernel runs
# (systemd.show_status; "quiet" alone would hide them, and the screen stood
# still until the login screen). The kernel's own messages stay out of them
# but for a critical one (quiet, loglevel=3; all of it is in the journal), and
# the console has the screen from the kernel's start (fbcon=nodefer: taken
# over at the first line instead, its first lines came out twice).
START_SHOWN = ("loglevel=3", "fbcon=nodefer", "systemd.show_status=true")
# Secure Boot. The firmware's own variables say whether it is on.
EFIVARS = Path("/sys/firmware/efi/efivars")
EFI_GLOBAL_VARIABLE = "8be4df61-93ca-11d2-aa0d-00e098032b8c"
# shim's variables.
SHIM_LOCK_GUID = "605dab50-e046-4300-abb6-3dd810dd8b23"
# This computer's key, inside the installed system; made by the secureboot
# tool (build/rootfs-overlay/usr/libexec/distro/secureboot).
SECUREBOOT_KEYS = Path("etc/oboro/secureboot")
# What the key is called on the ESP, for MokManager's "Enroll key from disk".
ENROL_FILE = "ENROLL_THIS_KEY_IN_MOKMANAGER.cer"
# The labels of the ESPs the installer makes, which MokManager lists them by.
ESP_LABEL = "OBORO_EFI"
ESP_LABEL_EXTERNAL = "OBORO_EXT"
# MokManager asks for a password before it enrols a key. The installer makes
# a one-time code and shows it: digits only, because MokManager reads the
# keyboard through the firmware, which knows nothing but the US layout, and
# the digit keys are where they are on every layout.
ENROL_CODE_DIGITS = 8
# The extended key usage "kernel modules" (shim refuses keys that have it).
MODULE_SIGNING_ONLY = "1.3.6.1.4.1.2312.16.1.2"


class InstallError(Exception):
    """The installation cannot continue. The message is shown to the user."""


# --- small helpers ---------------------------------------------------------

def log(message: str) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a") as handle:
        handle.write(f"{time.strftime('%H:%M:%S')} {message}\n")


def run(argv, *, stdin: str | None = None, check: bool = True) -> str:
    """Run a command, log it, return its stdout."""
    argv = [str(a) for a in argv]
    log("$ " + " ".join(argv))
    result = subprocess.run(argv, input=stdin, capture_output=True, text=True)
    for stream in (result.stdout, result.stderr):
        if stream.strip():
            log(stream.rstrip())
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()[-1:] or [""]
        raise InstallError(f"{argv[0]} failed ({result.returncode}): {detail[0]}")
    return result.stdout


def detect_firmware() -> Firmware:
    return Firmware.UEFI if Path("/sys/firmware/efi").is_dir() else Firmware.BIOS


def load_request(path: Path = REQUEST_FILE) -> tuple[InstallRequest, dict]:
    """Read the request the user confirmed. The firmware type is never taken
    from the file; it is what this machine actually booted with."""
    try:
        raw = json.loads(Path(path).read_text())
        request = request_from_raw(raw, detect_firmware())
    except (OSError, KeyError, ValueError) as exc:
        raise InstallError(f"no valid installation request in {path}: {exc}") from exc
    return request, raw


def request_from_raw(raw: dict, firmware: Firmware) -> InstallRequest:
    """The request as diskguard judges it. A partition chosen as the new root
    counts as released for replacement, and only that one does; a partition
    chosen to make room counts as released for shrinking."""
    replace = set(raw.get("replace_partitions", []))
    if raw.get("root_partition"):
        replace.add(raw["root_partition"])
    shrink = {raw["shrink_partition"]} if raw.get("shrink_partition") else set()
    return InstallRequest(
        scenario=Scenario(raw["scenario"]),
        target_disk=raw["target_disk"],
        firmware=firmware,
        confirmed_erase_of=raw.get("confirmed_erase_of"),
        confirmed_destroy_windows=bool(raw.get("confirmed_destroy_windows", False)),
        recovery_key_confirmed=bool(raw.get("recovery_key_confirmed", False)),
        replace_partitions=frozenset(replace),
        shrink_partitions=frozenset(shrink),
        target_identity=raw.get("target_identity"),
    )


def save_state(state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError) as exc:
        raise InstallError("the disk has not been prepared") from exc


def _plan_from_state(state: dict) -> ProtectionPlan:
    return ProtectionPlan(
        readonly_devices=tuple(state["readonly_devices"]),
        lock_firmware_variables=state["lock_firmware_variables"],
    )


def load_extras_manifest(source: Path = EXTRAS_SOURCE) -> dict:
    """What optional software this medium carries; empty if it carries none."""
    try:
        return json.loads((source / "extras.json").read_text())
    except (OSError, ValueError):
        return {}


def check_extras(selected: list[str], manifest: dict) -> None:
    missing = [name for name in selected if name not in manifest]
    if missing:
        raise InstallError(
            "this installation medium does not carry: " + ", ".join(missing))


def _table_entries(disk: str) -> dict[str, dict]:
    """Partition table of a disk as {node: {start, size, type, uuid}}."""
    out = run(["sfdisk", "--json", disk], check=False)
    try:
        parts = json.loads(out)["partitiontable"].get("partitions", [])
    except (ValueError, KeyError):
        return {}
    return {
        p["node"]: {k: p.get(k) for k in ("start", "size", "type", "uuid")} for p in parts
    }


def _firmware_entries() -> list[str]:
    """Boot entries and boot order as the firmware stores them."""
    out = run(["efibootmgr"], check=False)
    return sorted(l.strip() for l in out.splitlines() if re.match(r"Boot(Order|[0-9A-Fa-f]{4})", l))


_BOOT_ENTRY = re.compile(r"Boot([0-9A-Fa-f]{4})\*?\s+([^\t]*?)\s*(?:\t|$)")


def _remove_new_firmware_entry(before: list[str]) -> str:
    """Take back the firmware boot entry a boot loader step added before it
    failed, and the place it took at the front of the boot order. Only an entry
    of ours that was not there at the start is removed; the rest of the
    firmware's entries are left as they are. Never raises. Returns a sentence
    for the message to the user, or an empty string."""
    try:
        known = {m.group(1).upper() for line in before if (m := _BOOT_ENTRY.match(line))}
        order_before = next((l for l in before if l.startswith("BootOrder:")), None)
        removed = False
        for line in _firmware_entries():
            entry = _BOOT_ENTRY.match(line)
            if entry and entry.group(1).upper() not in known and entry.group(2) == BOOTLOADER_ID:
                run(["efibootmgr", "--delete-bootnum", "--bootnum", entry.group(1)], check=False)
                removed = True
        order_now = next((l for l in _firmware_entries() if l.startswith("BootOrder:")), None)
        if order_before and order_now != order_before:
            order = order_before.split(":", 1)[1].strip()
            run(["efibootmgr", "--bootorder", order], check=False)
            removed = True
        if removed:
            return ("The firmware boot entry that the installer had added was removed again, "
                    "and the boot order is as it was.")
    except Exception as exc:  # noqa: BLE001 - this runs while another failure is being handled
        log(f"could not take back the firmware boot entry: {exc}")
        return ("The installer may have added a boot entry to this computer's firmware. If the "
                "computer no longer starts Windows, choose it in the firmware's boot menu.")
    return ""


def parse_efi_flag(data: bytes) -> bool:
    """An EFI variable holding one byte, after its four bytes of attributes."""
    return len(data) >= 5 and data[4] == 1


def secure_boot_enabled(efivars: Path | None = None) -> bool:
    """Whether this computer was started with Secure Boot enforcing: the
    firmware checks shim, and shim checks what it starts. shim can be told to
    check nothing (mokutil --disable-validation); it then says so in
    MokSBStateRT, and Secure Boot is as good as off."""
    efivars = efivars or EFIVARS
    try:
        on = parse_efi_flag((efivars / f"SecureBoot-{EFI_GLOBAL_VARIABLE}").read_bytes())
    except OSError:
        return False
    try:
        unchecked = parse_efi_flag((efivars / f"MokSBStateRT-{SHIM_LOCK_GUID}").read_bytes())
    except OSError:
        unchecked = False
    return on and not unchecked


def has_tpm2(sysfs: Path | None = None, device: Path | None = None) -> bool:
    """Whether this computer has a TPM 2.0 that the system can use."""
    sysfs, device = sysfs or TPM_SYSFS, device or TPM_DEVICE
    try:
        return (sysfs / "tpm_version_major").read_text().strip() == "2" and device.exists()
    except OSError:
        return False


def grub_password_hash(password: str, salt: bytes | None = None, rounds: int = 10000) -> str:
    """What grub-mkpasswd-pbkdf2 prints for ``password``."""
    salt = salt if salt is not None else secrets.token_bytes(64)
    digest = hashlib.pbkdf2_hmac("sha512", password.encode(), salt, rounds, 64)
    return f"grub.pbkdf2.sha512.{rounds}.{salt.hex().upper()}.{digest.hex().upper()}"


def new_enrol_code() -> str:
    return "".join(secrets.choice("0123456789") for _ in range(ENROL_CODE_DIGITS))


def _enrol_key(cert: Path, efivars_locked: bool = False) -> str:
    """Ask shim to enrol this computer's key at the next start (MokManager
    shows the request and wants the code). Returns the code; it is in no file
    and no log, and only its hash ever reaches the firmware.

    ``efivars_locked``: an external disk's installation keeps the firmware's
    variables read-only. They are writable for this one call only: shim's
    request is all it writes, and finish() checks afterwards that the boot
    entries are what they were."""
    code = new_enrol_code()
    hash_file = STATE_DIR / "mok-password"
    hash_file.touch(mode=0o600)
    # SHA-512 crypt: MokManager does not know yescrypt.
    hash_file.write_text(hash_password(code, prefix=b"$6$") + "\n")
    try:
        if efivars_locked:
            run(["mount", "-o", "remount,rw", EFIVARS])
        run(["mokutil", "--import", cert, "--hash-file", hash_file])
    finally:
        hash_file.unlink(missing_ok=True)
        if efivars_locked:
            run(["mount", "-o", "remount,ro", EFIVARS], check=False)
    return code


def _fs_label(device: str) -> str:
    """A file system's label, as firmware menus and MokManager show it."""
    return run(["blkid", "-s", "LABEL", "-o", "value", device], check=False).strip()


def _partition_number(device: str) -> int:
    out = run(["lsblk", "--nodeps", "--noheadings", "--output", "PARTN", device]).strip()
    if not out.isdigit():
        raise InstallError(f"the partition number of {device} is unknown")
    return int(out)


def _create_firmware_entry(state: dict, loader: str) -> None:
    """The boot entry that starts shim from our own directory on the target
    disk's ESP, first in the boot order, as grub-install would have put its
    own. The ESP is on the target disk: diskguard's plan has checked that."""
    run(["efibootmgr", "--create", "--disk", state["target_disk"],
         "--part", str(_partition_number(state["esp_device"])),
         "--label", BOOTLOADER_ID, "--loader", loader])


def duplicate_entries(verbose_listing: str, order: list[str], partuuid: str, loader: str) -> list[str]:
    """Entries of ours that start the same file on the same ESP, all but the
    one that comes first in the boot order (the one just made)."""
    ours = []
    for line in verbose_listing.splitlines():
        entry = _BOOT_ENTRY.match(line)
        if entry and entry.group(2) == BOOTLOADER_ID and partuuid and partuuid.lower() in line.lower() \
                and loader.lower() in line.lower():
            ours.append(entry.group(1).upper())
    order = [n.upper() for n in order]
    ours.sort(key=lambda n: order.index(n) if n in order else len(order))
    return ours[1:]


def _drop_duplicate_firmware_entries(state: dict, loader: str) -> None:
    """An earlier installation onto the same ESP left an entry of ours that
    starts the very same file; the new one replaces it. Never raises: two
    entries that start the same system are untidy, not harmful."""
    try:
        partuuid = run(["blkid", "-s", "PARTUUID", "-o", "value", state["esp_device"]],
                       check=False).strip()
        listing = run(["efibootmgr", "--verbose"], check=False)
        order = next((l.split(":", 1)[1].strip().split(",") for l in listing.splitlines()
                      if l.startswith("BootOrder:")), [])
        for number in duplicate_entries(listing, order, partuuid, loader):
            run(["efibootmgr", "--delete-bootnum", "--bootnum", number], check=False)
    except Exception as exc:  # noqa: BLE001 - tidying up must not fail an installation
        log(f"could not tidy up the firmware boot entries: {exc}")


def output_of(argv) -> tuple[int, str]:
    """Run a command that only reads, and return its exit code and everything
    it printed: the file system tools say why on standard error."""
    argv = [str(a) for a in argv]
    log("$ " + " ".join(argv))
    result = subprocess.run(argv, capture_output=True, text=True)
    text = (result.stdout or "") + (result.stderr or "")
    if text.strip():
        log(text.rstrip())
    return result.returncode, text


def smallest_size(partition: str, fstype: str) -> int:
    """How small the file system on ``partition`` can become, by its own tool.
    Only reads; a btrfs is mounted read-only, without replaying its log.
    Raises shrinking.ShrinkError with the reason when it cannot be shrunk."""
    fstype = fstype.lower()
    if fstype == "ntfs":
        # Without --force: a volume Windows wants checked, or did not shut down
        # (hibernation, "Fast startup"), is refused with its reason.
        return shrinking.ntfs_min_size(output_of(["ntfsresize", "--info", "--no-progress-bar",
                                                  partition])[1])
    if fstype in ("ext2", "ext3", "ext4"):
        return shrinking.ext_min_size(output_of(["resize2fs", "-P", partition])[1],
                                      output_of(["dumpe2fs", "-h", partition])[1])
    if fstype == "btrfs":
        mnt = STATE_DIR / "shrink-probe"
        mnt.mkdir(parents=True, exist_ok=True)
        code, text = output_of(["mount", "-o", "ro,rescue=nologreplay", partition, mnt])
        if code != 0:
            raise shrinking.ShrinkError("btrfs-unreadable", text.strip())
        try:
            return shrinking.btrfs_min_size(output_of(["btrfs", "filesystem", "usage", "-b", mnt])[1])
        finally:
            output_of(["umount", mnt])
    raise shrinking.ShrinkError("shrink-unsupported", fstype)


def _shrink_filesystem(partition: str, fstype: str, new_size: int) -> None:
    """Shrink the file system on ``partition`` to ``new_size`` bytes, the way
    its own tool does it: a trial run first where the tool has one, and a
    check afterwards. Done before the partition is shortened, never after."""
    fstype = fstype.lower()
    if smallest_size(partition, fstype) > new_size:
        raise InstallError(f"{partition} holds more than fits into {new_size} bytes now")
    if fstype == "ntfs":
        run(["ntfsresize", "--no-action", "--force", "--no-progress-bar", "--size", str(new_size),
             partition], stdin="y\n")
        run(["ntfsresize", "--force", "--no-progress-bar", "--size", str(new_size), partition],
            stdin="y\n")
        code, text = output_of(["ntfsresize", "--info", "--force", "--no-progress-bar", partition])
        if code != 0:
            raise InstallError(f"{partition} does not read back after shrinking: {text.strip()[-200:]}")
    elif fstype in ("ext2", "ext3", "ext4"):
        # resize2fs wants a freshly checked file system. -p repairs only what
        # is safe without asking; exit codes 0 to 2 mean it is consistent.
        code, text = output_of(["e2fsck", "-f", "-p", partition])
        if code > 2:
            raise InstallError(f"{partition} has errors that need a check by hand: {text.strip()[-200:]}")
        run(["resize2fs", partition, f"{new_size // 1024}K"])
        code, text = output_of(["e2fsck", "-f", "-n", partition])
        if code != 0:
            raise InstallError(f"{partition} does not check clean after shrinking: {text.strip()[-200:]}")
    elif fstype == "btrfs":
        mnt = STATE_DIR / "shrink"
        mnt.mkdir(parents=True, exist_ok=True)
        run(["mount", partition, mnt])
        try:
            run(["btrfs", "filesystem", "resize", str(new_size), mnt])
        finally:
            run(["umount", mnt], check=False)
    else:
        raise InstallError(f"{fstype} cannot be shrunk")


def plan_shrink(inv: Inventory, raw: dict, encrypt: bool) -> Shrink:
    """The partition to shrink and its new size, from the share the user
    picked. The same rule as the window's proposal decides what is allowed,
    with the file system's own idea of how small it can get, read now."""
    path = raw["shrink_partition"]
    part = inv.partition(path)
    if part is None:
        raise InstallError(f"{path} is no longer there")
    try:
        need = smallest_size(path, part.fstype)
    except shrinking.ShrinkError as exc:
        raise InstallError(f"{path} cannot be shrunk now ({exc.code}) {exc.detail}".strip()) from exc
    number, first, last = _partition_region(part.disk, path)
    size = (last - first + 1) * 512
    disk = inv.disk(part.disk)
    oboro_min = MIN_ROOT_BYTES + (BOOT_SIZE_MIB * 1024**2 if encrypt else 0) \
        + (0 if disk and disk.esps else ESP_SIZE_MIB * 1024**2)
    split = shrinking.split_for(size, need, oboro_min)
    if split is None:
        raise InstallError(f"{path} has no room for {oboro_min} bytes")
    try:
        share = shrinking.checked_share(split, int(raw.get("oboro_size") or split.recommended))
    except shrinking.ShrinkError as exc:
        raise InstallError(f"the size asked for does not fit: {exc.detail}") from exc
    return Shrink(partition=path, number=number, first=first, last=last,
                  new_size=shrinking.round_down(size - share), fstype=part.fstype)


def _lock(state: dict) -> None:
    """Apply the write blocks and make sure the kernel really enforces them."""
    for command in lock_commands(_plan_from_state(state)):
        run(command)
    for device in state["readonly_devices"]:
        if run(["blockdev", "--getro", device]).strip() != "1":
            raise InstallError(f"{device} could not be write-protected")


def largest_free_bytes(disk: str) -> int:
    """Size of the largest unallocated region, from ``sfdisk --list-free``.

    Its table rows are "start end sectors bytes"; only rows made of numbers
    are read, so the header lines are skipped whatever they say."""
    out = run(["sfdisk", "--list-free", "--bytes", disk], check=False)
    return parse_largest_free(out)


def parse_largest_free(listing: str) -> int:
    region = parse_largest_free_region(listing)
    return region[2] if region else 0


def largest_free_region(disk: str) -> tuple[int, int, int] | None:
    """The largest unallocated region as (first sector, last sector, bytes),
    or None when there is none."""
    out = run(["sfdisk", "--list-free", "--bytes", disk], check=False)
    return parse_largest_free_region(out)


def parse_largest_free_region(listing: str) -> tuple[int, int, int] | None:
    regions = []
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) == 4 and all(f.isdigit() for f in fields):
            regions.append((int(fields[0]), int(fields[1]), int(fields[3])))
    # The first of the largest, as sgdisk's --largest-new picks it.
    return max(regions, key=lambda r: r[2], default=None)


def _settle(disk: str) -> None:
    run(["partprobe", disk], check=False)
    run(["udevadm", "settle", "--timeout=30"], check=False)


def _find_by_label(disk: str, label: str) -> str:
    for _ in range(10):
        inv = scan()
        target = inv.disk(disk)
        if target:
            for part in target.partitions:
                if part.label == label:
                    return part.path
        time.sleep(1)
        _settle(disk)
    raise InstallError(f"the new partition {label} did not appear on {disk}")


def release_user_mounts(disk_path: str) -> Inventory:
    """Unmount what the desktop mounted from the target disk (a plugged-in USB
    disk is mounted automatically) and return a fresh scan of the machine.

    Writing to a disk with a mounted file system corrupts that file system, and
    the write block on the kept partitions would turn the desktop's next write
    into an I/O error. So this stops the installation if a mount cannot be
    undone, with the reason ``umount`` gave, and if the disk is in use by the
    running system after all."""
    inv = scan()
    disk = inv.disk(disk_path)
    if disk is None:
        raise InstallError(f"{disk_path} is no longer there")
    if disk.is_in_use:
        raise InstallError(f"{disk_path} is {disk.in_use_reason}")
    if disk.user_mounts:
        # Innermost first, so that a mount inside another one goes before it.
        for mountpoint in sorted(disk.user_mounts, key=lambda m: m.count("/"), reverse=True):
            run(["umount", mountpoint])
        inv = scan()
        disk = inv.disk(disk_path)
    if disk is None or disk.all_mountpoints:
        left = ", ".join(disk.all_mountpoints) if disk else disk_path
        raise InstallError(f"{disk_path} is still mounted ({left}); unmount it and try again")
    return inv


def _uuid(device: str) -> str:
    value = run(["blkid", "-s", "UUID", "-o", "value", device]).strip()
    if not value:
        raise InstallError(f"{device} has no file system UUID")
    return value


# --- backup ----------------------------------------------------------------

def new_backup_dir() -> Path:
    """A directory for this run's backup, never one that already exists. A
    retry after a failure must not overwrite what the first run saved: the first
    run's tables are the ones from before anything was written."""
    root = STATE_DIR / "backup"
    root.mkdir(parents=True, exist_ok=True)
    # The time stamp keeps the directories in the order they were made.
    return Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%dT%H%M%S-"), dir=root))


def _save_table(disk: str, run_dir: Path, required: bool) -> None:
    """Save a disk's partition table. For the disk about to be written, a dump
    that fails or comes back empty stops the installation. Other disks are
    write-protected anyway; an unreadable one must not stop an installation
    onto a different disk."""
    try:
        dump = run(["sfdisk", "--dump", disk])
        if not re.search(r"^label:\s*\S+", dump, re.MULTILINE):
            raise InstallError(f"sfdisk --dump {disk} printed no partition table")
    except InstallError as exc:
        if required:
            raise InstallError(
                f"the partition table of {disk} could not be saved, so nothing was "
                f"written: {exc}") from exc
        log(f"partition table of {disk} not saved ({exc}); the disk is write-protected")
        return
    (run_dir / f"{Path(disk).name}.sfdisk").write_text(dump)


def _save_esp(esp: str, inv: Inventory, run_dir: Path) -> None:
    """Save the files of an EFI system partition, mounted read-only."""
    part = inv.partition(esp)
    if part is not None and not part.fstype:
        log(f"{esp} has no file system; there are no files to save")
        return
    mnt = STATE_DIR / "esp-backup"
    mnt.mkdir(exist_ok=True)
    run(["mount", "-o", "ro", esp, mnt])
    try:
        run(["tar", "-C", mnt, "-cf", run_dir / f"esp-{Path(esp).name}.tar", "."])
    finally:
        run(["umount", mnt])


def esp_fallback_taken(esp: str) -> bool:
    """Whether the removable media path of an ESP (EFI/BOOT/BOOTX64.EFI)
    already starts something other than Oboro OS. An external Oboro OS puts
    the key to enrol beside it, at the top of the ESP; anything else there is
    another system's, which a firmware may start from this very path."""
    mnt = STATE_DIR / "esp-check"
    mnt.mkdir(exist_ok=True)
    run(["mount", "-o", "ro", esp, mnt])
    try:
        # vfat looks names up without regard to case, as the firmware does.
        return (mnt / "EFI/BOOT/BOOTX64.EFI").exists() and not (mnt / ENROL_FILE).exists()
    finally:
        run(["umount", mnt])


def backup_before_writing(plan: ProtectionPlan, inv: Inventory, target_path: str) -> Path:
    """Save the partition tables and the ESP files the plan asks for, into a
    fresh directory. Returns it."""
    run_dir = new_backup_dir()
    for disk in plan.backup_partition_tables:
        _save_table(disk, run_dir, required=disk == target_path)
    for esp in plan.backup_esps:
        _save_esp(esp, inv, run_dir)
    return run_dir


def backup_note(run_dir: Path) -> str:
    return (f"The partition tables from before the installation were saved in {run_dir}. "
            "That folder is in memory and is gone when the computer restarts, so copy "
            "it somewhere safe first if you may need it.")


# --- stages ----------------------------------------------------------------

def _partition_region(disk: str, partition: str) -> tuple[int, int, int]:
    """(number, first sector, last sector) of a partition, from sfdisk."""
    entry = _table_entries(disk).get(partition)
    if not entry or entry.get("start") is None or entry.get("size") is None:
        raise InstallError(f"the position of {partition} on {disk} is unknown")
    start, size = int(entry["start"]), int(entry["size"])
    return _partition_number(partition), start, start + size - 1


def prepare(request_file: Path = REQUEST_FILE, passphrase: str | None = None) -> dict:
    """Check, back up, write-protect, partition, format and mount. With
    ``"encrypt": true`` in the request the root goes into a LUKS volume
    locked with ``passphrase``, which reaches cryptsetup on its standard
    input only."""
    req, raw = load_request(request_file)
    inv = scan()
    encrypt = bool(raw.get("encrypt"))
    if encrypt and not passphrase:
        raise InstallError("an encrypted installation needs a password for the disk")
    tpm_unlock = bool(raw.get("tpm_unlock"))
    if tpm_unlock and not encrypt:
        raise InstallError("only an encrypted system can be opened with the TPM")

    verdict = evaluate(inv, req)
    if not verdict.allowed:
        raise InstallError("installation refused: " + "; ".join(verdict.blockers))
    # Found out now rather than after the disk has been written.
    check_extras(list(raw.get("extras", [])), load_extras_manifest())

    root_partition = raw.get("root_partition")
    # How much the new system takes when the user picked less than all (the
    # rest stays free). Making room has a share of its own (plan_shrink), and
    # a partition that is replaced is used as it is.
    oboro_size = None
    if raw.get("oboro_size") is not None and not raw.get("shrink_partition"):
        if root_partition:
            raise InstallError("a partition that is replaced is used whole; no size can be asked for")
        if isinstance(raw["oboro_size"], bool) or not isinstance(raw["oboro_size"], int):
            raise InstallError(f"the size asked for is not a number of bytes: {raw['oboro_size']!r}")
        oboro_size = raw["oboro_size"]
    free = None
    free_region = None
    if req.scenario.keeps_partitions and not root_partition and not raw.get("shrink_partition"):
        found = largest_free_region(req.target_disk)
        free = found[2] if found else 0
        free_region = (found[0], found[1]) if found else None
    region = None
    target_disk = inv.disk(req.target_disk)
    # The partition is deleted and new ones are made in its place: /boot for
    # an encrypted system, an ESP for an external disk that has none.
    if root_partition and (encrypt or (target_disk is not None and not target_disk.esps)):
        region = _partition_region(req.target_disk, root_partition)
    shrink = plan_shrink(inv, raw, encrypt) if raw.get("shrink_partition") else None
    if shrink:
        free = None
    labels = Labels(secrets.token_hex(4))
    layout: Layout = plan_layout(
        inv, req, labels, root_partition=root_partition, largest_free_bytes=free,
        encrypt=encrypt, root_region=region, shrink=shrink,
        oboro_size=oboro_size, free_region=free_region,
    )
    violations = check_operations(inv, req, list(layout.operations))
    if violations:
        raise InstallError("installation refused: " + "; ".join(violations))

    # Before the first read-only block, backup or write: a mounted file system
    # on the target would be damaged by all three. From here on the picture of
    # the machine is the one taken after the unmount.
    inv = release_user_mounts(req.target_disk)

    # An external disk starts through the removable media path of its ESP. One
    # that is there already may start another system from that very path: it
    # is never overwritten.
    if req.scenario.isolated and layout.reuse_esp and esp_fallback_taken(layout.reuse_esp):
        raise InstallError(
            f"installation refused: esp-fallback-taken: the EFI system partition "
            f"{layout.reuse_esp} already starts another system from EFI/BOOT/BOOTX64.EFI, "
            "which an external disk needs for its own boot loader")

    plan = protection_plan(inv, req)
    target = inv.disk(req.target_disk)

    # What must be identical afterwards: every partition we do not create or
    # replace ourselves, on every disk.
    protected: dict[str, dict] = {}
    shrunk: dict[str, dict] = {}
    for disk in inv.disks:
        entries = _table_entries(disk.path)
        if disk.path == target.path:
            if not req.scenario.keeps_partitions:
                continue
            # The partition given up is formatted, or, for an encrypted
            # system, replaced by two new ones under the same number.
            entries.pop(root_partition or "", None)
            # The partition shrunk keeps all but its size, which is checked
            # against what was planned.
            if shrink and shrink.partition in entries:
                resized = dict(entries.pop(shrink.partition))
                resized["size"] = shrink.new_size // 512
                shrunk[shrink.partition] = resized
        protected.update(entries)

    run_dir = backup_before_writing(plan, inv, target.path)

    uefi = req.firmware is Firmware.UEFI
    state = {
        "request": raw,
        "firmware": req.firmware.value,
        "target_disk": target.path,
        "readonly_devices": list(plan.readonly_devices),
        "lock_firmware_variables": plan.lock_firmware_variables and uefi,
        "protected": protected,
        "firmware_entries": _firmware_entries() if uefi else None,
        "locked": False,
        "target_root": str(TARGET),
        "backup_dir": str(run_dir),
        "encrypt": encrypt,
        "tpm_unlock": tpm_unlock,
        # Partitions made smaller, as they must look afterwards.
        "shrunk": shrunk,
    }
    save_state(state)

    state["locked"] = True
    save_state(state)
    _lock(state)

    # From the first write on, the backup is all that is left of the old tables.
    # It is in memory, so a failure has to say where it is and that it will not
    # survive a restart.
    try:
        _write_target(state, layout, labels, target.path, passphrase)
    except InstallError as exc:
        raise InstallError(f"{exc}\n\n{backup_note(run_dir)}") from exc
    return state


def _write_target(state: dict, layout: Layout, labels: Labels, target_path: str,
                  passphrase: str | None = None) -> None:
    """Partition, format and mount the target; adds what it made to ``state``."""
    uefi = state["firmware"] == Firmware.UEFI.value
    # --- make room ---------------------------------------------------------
    # The file system first, then its partition: a partition shorter than its
    # file system would cut it off.
    if layout.shrink:
        _shrink_filesystem(*layout.shrink)
    # --- partition ---------------------------------------------------------
    for argv, stdin in layout.commands:
        run(argv, stdin=stdin)
    _settle(target_path)
    # Re-reading a partition table recreates the partition devices and with
    # them their read-only flag, so the blocks are put in place again.
    _lock(state)
    root = layout.reuse_root or _find_by_label(target_path, labels.root)
    esp = None
    if uefi:
        esp = layout.reuse_esp or _find_by_label(target_path, labels.esp)
    boot = _find_by_label(target_path, labels.boot) if layout.encrypt else None

    # --- format ------------------------------------------------------------
    # A desktop session mounts the new partitions of a plugged-in disk as soon
    # as they appear, and mkfs refuses a mounted device.
    release_user_mounts(target_path)
    if layout.creates_esp:
        # MokManager's "Enroll key from disk" lists ESPs by their label: an
        # external disk's must not look like that of an Oboro OS inside.
        external = Scenario(state["request"]["scenario"]).isolated
        run(["mkfs.vfat", "-F", "32", "-n", ESP_LABEL_EXTERNAL if external else ESP_LABEL, esp])
    run(["wipefs", "--all", root])
    filesystem = root
    if layout.encrypt:
        # LUKS2 with cryptsetup's own choice of cipher and key derivation,
        # measured on this computer. The password goes in on standard input,
        # never as an argument.
        run(["cryptsetup", "luksFormat", "--type", "luks2", "--batch-mode", "--label", "oboro",
             "--key-file=-", root], stdin=passphrase)
        state["crypt_open"] = True
        save_state(state)
        run(["cryptsetup", "open", "--key-file=-", root, CRYPT_NAME], stdin=passphrase)
        if state.get("tpm_unlock"):
            _add_tpm_enrol_key(root, passphrase)
        filesystem = f"/dev/mapper/{CRYPT_NAME}"
        run(["wipefs", "--all", boot])
        run(["mkfs.ext4", "-F", "-q", "-L", "oboro-boot", boot])
    run(["mkfs.btrfs", "--force", "--label", "oboro", filesystem])

    # --- mount -------------------------------------------------------------
    top = STATE_DIR / "btrfs-top"
    top.mkdir(exist_ok=True)
    run(["mount", filesystem, top])
    try:
        run(["btrfs", "subvolume", "create", top / "@"])
        run(["btrfs", "subvolume", "create", top / "@home"])
    finally:
        run(["umount", top])
    TARGET.mkdir(parents=True, exist_ok=True)
    run(["mount", "-o", f"subvol=@,{BTRFS_OPTIONS}", filesystem, TARGET])
    (TARGET / "home").mkdir(exist_ok=True)
    run(["mount", "-o", f"subvol=@home,{BTRFS_OPTIONS}", filesystem, TARGET / "home"])
    if boot:
        (TARGET / "boot").mkdir(exist_ok=True)
        run(["mount", boot, TARGET / "boot"])
    if esp:
        (TARGET / "boot/efi").mkdir(parents=True, exist_ok=True)
        run(["mount", "-o", "umask=0077", esp, TARGET / "boot/efi"])

    state.update(root_device=root, esp_device=esp, root_uuid=_uuid(filesystem),
                 esp_uuid=_uuid(esp) if esp else None, mounted=True,
                 boot_device=boot, boot_uuid=_uuid(boot) if boot else None,
                 luks_uuid=_uuid(root) if layout.encrypt else None)
    save_state(state)


def mount_api() -> None:
    """Mount /dev, /proc, /sys and /run into the target. Done after the system
    has been copied, so that the copy does not have to step around them."""
    load_state()
    for name in ("dev", "sys"):
        run(["mount", "--rbind", f"/{name}", TARGET / name])
        # Without this, unmounting the target would unmount the host's own.
        run(["mount", "--make-rslave", TARGET / name])
    run(["mount", "-t", "proc", "proc", TARGET / "proc"])
    run(["mount", "--bind", "/run", TARGET / "run"])
    run(["mount", "--make-slave", TARGET / "run"])


def install_extras() -> list[str]:
    """Install the optional software the user picked into the target, from
    the binary packages on the installation medium. Returns what was added."""
    state = load_state()
    selected = list(state["request"].get("extras", []))
    if not selected:
        return []
    manifest = load_extras_manifest()
    check_extras(selected, manifest)

    # Portage wants to write into its package directory, and the medium is
    # read-only, so the packages are copied into the target for the duration.
    stage = TARGET / "var/tmp/oboro-extras"
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(EXTRAS_SOURCE, stage)
    kernel_args: list[str] = []
    try:
        atoms: list[str] = []
        for name in selected:
            entry = manifest[name]
            atoms += entry["packages"]
            kernel_args += entry.get("kernel_args", [])
            if entry.get("mask"):
                # Keeps a legacy driver series from being "updated" to one
                # that no longer supports the card.
                mask = TARGET / "etc/portage/package.mask"
                mask.mkdir(parents=True, exist_ok=True)
                (mask / f"oboro-{name}").write_text(entry["mask"] + "\n")
            if entry.get("modprobe"):
                conf = TARGET / "etc/modprobe.d"
                conf.mkdir(parents=True, exist_ok=True)
                (conf / f"oboro-{name}.conf").write_text(entry["modprobe"] + "\n")
        # Only packages from the medium, nothing from the network. They are
        # unsigned local builds, trusted like the live system beside them.
        run(["chroot", TARGET, "env", "PKGDIR=/var/tmp/oboro-extras",
             "FEATURES=-getbinpkg -binpkg-request-signature",
             "emerge", "--usepkgonly", "--quiet", "--color=n", *atoms])
    finally:
        shutil.rmtree(stage, ignore_errors=True)

    record = TARGET / "var/lib/oboro-installer"
    record.mkdir(parents=True, exist_ok=True)
    (record / "extras").write_text("\n".join(selected) + "\n")
    state["extras_installed"] = selected
    state["kernel_args"] = sorted(set(kernel_args))
    save_state(state)
    return selected


def _request_from_state(state: dict) -> InstallRequest:
    return request_from_raw(state["request"], Firmware(state["firmware"]))


def encryption_args(luks_uuid: str, console_keymap: str, tpm: bool = False) -> list[str]:
    """What the initramfs needs to open the encrypted root: which volume, and
    the keyboard layout to ask for its password with. The initramfs carries
    every console keymap; without this it would ask with the US layout. With
    ``tpm`` it first asks the TPM, and falls back to the password when the TPM
    holds no key for the volume or will not give it out; and it measures the
    key of the volume it opened into PCR 15, which ends what the TPM gives out
    (a disk put in place of this one cannot get this one's key)."""
    return [f"rd.luks.name={luks_uuid}={CRYPT_NAME}", f"rd.luks.options={crypt_options(tpm)}",
            f"rd.vconsole.keymap={console_keymap}"]


def crypt_options(tpm: bool) -> str:
    """The options of the encrypted volume, for crypttab and rd.luks.options."""
    return "discard,tpm2-device=auto,tpm2-measure-pcr=yes" if tpm else "discard"


def uki_cmdline(luks_args: list[str], kernel_args: list[str], lockdown: bool = False) -> str:
    """What the unified kernel images of an encrypted system start the kernel
    with (/etc/kernel/cmdline): the root on the opened volume, an initramfs
    that never opens a shell, no resume from hibernation, no partition used
    for its type alone, and with ``lockdown`` (Secure Boot on) a kernel locked
    down against changes to itself. console=tty0 as the kernel chose by itself
    before: without any console=, systemd-stub adds the serial port it finds
    (and a login on it). The start shows systemd's lines (START_SHOWN)."""
    return " ".join([f"root={CRYPT_ROOT}", "ro", "rootflags=subvol=@", *luks_args,
                     "quiet", *START_SHOWN, "console=tty0", *kernel_args, *INITRAMFS_LOCKDOWN,
                     NO_RESUME, *NO_GPT_AUTO, *(KERNEL_LOCKDOWN if lockdown else ())])


def fstab_lines(root_uuid: str, encrypted: bool) -> list[str]:
    """/ and /home in /etc/fstab: on an encrypted system by the opened volume,
    not by a UUID that a file system elsewhere could carry as well."""
    source = CRYPT_ROOT if encrypted else f"UUID={root_uuid}"
    return [
        f"{source}  /      btrfs  subvol=@,{BTRFS_OPTIONS}      0 0",
        f"{source}  /home  btrfs  subvol=@home,{BTRFS_OPTIONS}  0 0",
    ]


def boot_mount_problem(fstab: str) -> str | None:
    """What is wrong with how /etc/fstab mounts the unencrypted /boot
    partition; None when it is mounted with every one of BOOT_OPTIONS."""
    for line in fstab.splitlines():
        fields = line.split()
        if len(fields) >= 4 and not fields[0].startswith("#") and fields[1] == "/boot":
            missing = [o for o in BOOT_OPTIONS if o not in fields[3].split(",")]
            if missing:
                return f"/etc/fstab mounts /boot without {', '.join(missing)}"
            return None
    return "/etc/fstab does not mount /boot"


def _keep_initramfs_for_images() -> None:
    """The initramfs that was just unpacked into /boot goes into the encrypted
    system as well, for the secureboot tool to make the kernel images with:
    from here on nothing on /boot is taken into an image."""
    store = TARGET / UKI_STORE
    store.mkdir(parents=True, exist_ok=True)
    os.chmod(store, 0o700)
    for image in sorted((TARGET / "boot").glob("initramfs-*.img")):
        version = image.name[len("initramfs-"):-len(".img")]
        if version == "live" or not (TARGET / "lib/modules" / version / "vmlinuz").exists():
            continue
        kept = store / image.name
        shutil.copyfile(image, kept)
        os.chmod(kept, 0o600)


def _add_tpm_enrol_key(root: str, passphrase: str) -> None:
    """A second key for the volume, random, in memory until the target can
    keep it (``_keep_tpm_enrol_key``). The password unlocks the volume for
    cryptsetup on its standard input."""
    TPM_KEY_STAGE.unlink(missing_ok=True)
    fd = os.open(TPM_KEY_STAGE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
    with os.fdopen(fd, "wb") as handle:
        handle.write(secrets.token_bytes(64))
    run(["cryptsetup", "luksAddKey", "--batch-mode", "--key-file=-", root, str(TPM_KEY_STAGE)],
        stdin=passphrase)


def _keep_tpm_enrol_key() -> None:
    """The key goes into the installed system, readable by root only, and
    leaves memory."""
    target = TARGET / TPM_KEY
    target.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(target.parent, 0o700)
    target.unlink(missing_ok=True)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
    with os.fdopen(fd, "wb") as handle:
        handle.write(TPM_KEY_STAGE.read_bytes())
    TPM_KEY_STAGE.unlink()


def grub_lock_lines() -> list[str]:
    """For a system the TPM opens: nobody may edit a boot entry or reach
    GRUB's command line. What protects the disk is that GRUB can only start
    signed kernel images whose command line is part of the signature; the
    lock keeps the menu from being a tool for trying. GRUB gets a superuser
    whose password nobody knows; the entries themselves stay open to everyone
    (access level 0). GRUB's own BootNext entries (Windows next to BitLocker)
    know no access levels, so ours replace them: /etc/grub.d/32_oboro_bootnext."""
    return [
        f'GRUB_USERS="oboro;0;pbkdf2;{grub_password_hash(secrets.token_urlsafe(32))}"',
        "GRUB_UNRESTRICTED_ACCESS_LEVEL=0",
        "GRUB_DISABLE_BOOTNEXT=true",
        # Exported: grub-mkconfig hands the scripts only the variables it
        # knows itself, and 32_oboro_bootnext would never see it.
        "export GRUB_OBORO_BOOTNEXT=true",
    ]


def bootloader(distributor: str = "Oboro OS", console_keymap: str = "us") -> dict:
    state = load_state()
    req = _request_from_state(state)

    fstab = ["# Written by the installer.", *fstab_lines(state["root_uuid"], bool(state.get("luks_uuid")))]
    if state.get("boot_uuid"):
        fstab.append(f"UUID={state['boot_uuid']}  /boot  ext4  {','.join(BOOT_OPTIONS)}  0 2")
    if state["esp_uuid"]:
        fstab.append(f"UUID={state['esp_uuid']}  /boot/efi  vfat  umask=0077  0 2")
    (TARGET / "etc/fstab").write_text("\n".join(fstab) + "\n")
    luks_args: list[str] = []
    tpm = bool(state.get("tpm_unlock"))
    if state.get("luks_uuid"):
        (TARGET / "etc/crypttab").write_text(
            "# Written by the installer: the encrypted system, opened by the initramfs.\n"
            f"{CRYPT_NAME}  UUID={state['luks_uuid']}  none  luks,{crypt_options(tpm)}\n")
        luks_args = encryption_args(state["luks_uuid"], console_keymap, tpm=tpm)
        if tpm:
            _keep_tpm_enrol_key()

    uefi = req.firmware is Firmware.UEFI
    secure_boot = uefi and secure_boot_enabled()
    # An encrypted system starts from signed unified kernel images, so that
    # nothing on the unencrypted /boot can change what starts: their command
    # line is fixed here, the secureboot tool makes them. The TPM opens only
    # such a system.
    uki = bool(state.get("luks_uuid")) and uefi
    state["uki"] = uki
    if uki:
        cmdline = TARGET / KERNEL_CMDLINE
        cmdline.parent.mkdir(parents=True, exist_ok=True)
        cmdline.write_text(uki_cmdline(luks_args, state.get("kernel_args", []), lockdown=secure_boot) + "\n")
        _keep_initramfs_for_images()
    # A fresh look at the disks: the new ESP exists only now.
    plan = plan_grub_install(
        scan(), req,
        esp_device=state["esp_device"] or "",
        esp_mountpoint="/boot/efi",
        boot_directory="/boot",
        bootloader_id=BOOTLOADER_ID,
        secure_boot=secure_boot,
        uki=uki,
    )

    defaults = TARGET / "etc/default/grub"
    existing = defaults.read_text() if defaults.exists() else ""
    marker = "# --- written by the installer ---"
    block = "\n".join([
        marker,
        f'GRUB_DISTRIBUTOR="{distributor}"',
        "GRUB_TIMEOUT=5",
        'GRUB_CMDLINE_LINUX_DEFAULT="' + " ".join(["quiet", *START_SHOWN, *state.get("kernel_args", [])]) + '"',
        # Also for the recovery entries: they need the root opened as well.
        # No partition is used for its type alone (see NO_GPT_AUTO).
        'GRUB_CMDLINE_LINUX="' + " ".join([*luks_args, *NO_GPT_AUTO]) + '"',
        # With BitLocker present, Windows must be started by the firmware.
        f"GRUB_DISABLE_OS_PROBER={'false' if plan.probe_other_systems else 'true'}",
        *(grub_lock_lines() if tpm else []),
    ]) + "\n"
    defaults.write_text(existing.split(marker)[0].rstrip("\n") + "\n\n" + block)

    try:
        # On UEFI: shim, MokManager and a GRUB signed with this computer's
        # key go to the ESP, and the kernel is signed (or, for the TPM, the
        # kernel images are made). No firmware variable is written by this call.
        run(["chroot", TARGET, *plan.argv])
        if plan.writes_firmware_entry:
            _create_firmware_entry(state, plan.loader)
        run(["chroot", TARGET, "grub-mkconfig", "-o", "/boot/grub/grub.cfg"])
    except InstallError as exc:
        # The new entry is first in the firmware's boot order. Without a menu
        # file it starts into a bare prompt, and the computer no longer starts
        # Windows by itself.
        note = _remove_new_firmware_entry(state["firmware_entries"]) \
            if plan.writes_firmware_entry and state.get("firmware_entries") else ""
        raise InstallError(f"{exc}\n\n{note}" if note else str(exc)) from exc
    if plan.writes_firmware_entry:
        _drop_duplicate_firmware_entries(state, plan.loader)

    code = None
    if not uefi:
        enrolment = "none"
    elif plan.enrol_key:
        try:
            code = _enrol_key(TARGET / SECUREBOOT_KEYS / "MOK.cer",
                              efivars_locked=bool(state.get("lock_firmware_variables")))
            enrolment = "queued"
        except InstallError as exc:
            # The system is installed and starts once the key is enrolled from
            # the ESP; the last page says how.
            log(f"the key could not be queued for enrolment: {exc}")
            enrolment = "from-disk"
    elif secure_boot or req.scenario.isolated:
        # Secure Boot on and no request allowed (isolated), or a disk that
        # will meet other computers: the key is enrolled from the disk.
        enrolment = "from-disk"
    else:
        # Secure Boot is off. Should it be switched on one day, the key is
        # on the ESP.
        enrolment = "none"

    state["bootloader"] = {
        "argv": list(plan.argv),
        "writes_firmware_entry": plan.writes_firmware_entry,
        "probe_other_systems": plan.probe_other_systems,
        "loader": plan.loader,
        "loader_directory": plan.loader_directory,
    }
    state["secure_boot"] = {
        "enabled": secure_boot,
        "enrolment": enrolment,
        # Where MokManager's "Enroll key from disk" finds the key: at the top
        # of an external disk's ESP, in our directory on a shared one.
        "key_file": ENROL_FILE if req.scenario.isolated
        else f"{plan.loader_directory}/{ENROL_FILE}",
        # The name MokManager lists that ESP by.
        "volume": _fs_label(state["esp_device"]) if state.get("esp_device") else "",
    } if uefi else {"enabled": False, "enrolment": "none"}
    save_state(state)
    # The code goes to the window and nowhere else: not into the state file.
    if code:
        return {**state, "secure_boot": {**state["secure_boot"], "code": code}}
    return state


def verify_encryption() -> list[str]:
    """Read an encrypted system back the way it will start: the LUKS volume,
    /etc/crypttab, the kernel arguments in the boot menu, and an initramfs
    that can open the volume and ask with the right layout. Empty when the
    system is not encrypted."""
    state = load_state()
    uuid = state.get("luks_uuid")
    if not state.get("encrypt"):
        return []
    problems: list[str] = []
    if not uuid:
        return ["the encrypted volume has no UUID"]
    try:
        run(["cryptsetup", "isLuks", state["root_device"]])
    except InstallError:
        problems.append(f"{state['root_device']} holds no LUKS volume")
    crypttab = (TARGET / "etc/crypttab").read_text() if (TARGET / "etc/crypttab").exists() else ""
    if f"UUID={uuid}" not in crypttab:
        problems.append("/etc/crypttab does not name the encrypted volume")
    menu = TARGET / "boot/grub/grub.cfg"
    menu_text = menu.read_text() if menu.exists() else ""
    tpm = bool(state.get("tpm_unlock"))
    uki = bool(state.get("uki"))
    # With kernel images they carry the command line; the menu only starts them.
    cmdline_file = TARGET / KERNEL_CMDLINE
    cmdline = cmdline_file.read_text() if cmdline_file.exists() else ""
    if f"rd.luks.name={uuid}={CRYPT_NAME}" not in (cmdline if uki else menu_text):
        problems.append("the kernel images do not open the encrypted volume" if uki
                        else "the boot menu does not open the encrypted volume")
    fstab = (TARGET / "etc/fstab").read_text() if (TARGET / "etc/fstab").exists() else ""
    for mountpoint in ("/", "/home"):
        if not re.search(rf"^{re.escape(CRYPT_ROOT)}\s+{re.escape(mountpoint)}\s", fstab, re.M):
            problems.append(f"/etc/fstab does not mount {mountpoint} from the opened volume")
    if state.get("boot_uuid"):
        problem = boot_mount_problem(fstab)
        if problem:
            problems.append(problem)
    initramfs = sorted((TARGET / "boot").glob("initramfs-*.img"))
    if not initramfs:
        problems.append("there is no initramfs in /boot")
    for image in initramfs:
        listing = run(["chroot", TARGET, "lsinitrd", f"/boot/{image.name}"], check=False)
        if "systemd-cryptsetup" not in listing:
            problems.append(f"{image.name} cannot open an encrypted volume")
        if state.get("tpm_unlock") and "libtss2-esys" not in listing:
            problems.append(f"{image.name} cannot ask the TPM")
        if uki and "hibernate-resume" in listing:
            problems.append(f"{image.name} can resume from hibernation")
    if uki:
        problems += _verify_kernel_images(menu_text, cmdline, lockdown=_secure_boot_on(state))
    if tpm:
        problems += _verify_tpm_binding(state, crypttab, menu_text, cmdline)
    return problems


def own_entries(menu: str) -> str:
    """grub.cfg without what os-prober wrote about other systems on the disks."""
    return re.sub(r"^### BEGIN /etc/grub\.d/30_os-prober ###$.*?^### END /etc/grub\.d/30_os-prober ###$",
                  "", menu, flags=re.M | re.S)


def _secure_boot_on(state: dict) -> bool:
    """Whether the installation was made with Secure Boot on."""
    return bool((state.get("secure_boot") or {}).get("enabled"))


def _verify_tpm_unlock(state: dict, crypttab: str, menu: str, cmdline: str) -> list[str]:
    """Everything a system the TPM opens must be."""
    return (_verify_kernel_images(menu, cmdline, lockdown=_secure_boot_on(state))
            + _verify_tpm_binding(state, crypttab, menu, cmdline))


def _verify_kernel_images(menu: str, cmdline: str, lockdown: bool = False) -> list[str]:
    """An encrypted system that starts from signed kernel images: their command
    line, and a boot menu that starts nothing else."""
    problems: list[str] = []
    if f"root={CRYPT_ROOT}" not in cmdline.split():
        problems.append(f"the kernel images' command line does not take the root from {CRYPT_ROOT}")
    if re.search(r"(^|\s)root=UUID=", cmdline):
        problems.append("the kernel images' command line finds the root by its UUID")
    if not (TARGET / UKI_STORE).is_dir() or (TARGET / UKI_STORE).stat().st_mode & 0o077:
        problems.append(f"/{UKI_STORE} is missing or readable by others than root")
    for option in (*INITRAMFS_LOCKDOWN, NO_RESUME, *NO_GPT_AUTO, *(KERNEL_LOCKDOWN if lockdown else ())):
        if option not in cmdline.split():
            problems.append(f"the kernel images' command line lacks {option}")
    # Only signed kernel images: an entry that starts a bare kernel would start
    # it with whatever command line and initramfs /boot holds. Other systems
    # os-prober found are left aside: GRUB has no linux command to start them.
    if re.search(r"^\s*(linux|initrd)\s", own_entries(menu), re.M):
        problems.append("the boot menu starts bare kernels")
    if not re.search(rf"^\s*chainloader\s+\S*/{UKI_DIR.name}/oboro-[^/\s]+\.efi\s*$", menu, re.M):
        problems.append("the boot menu starts no kernel image")
    if (TARGET / "etc/grub.d/10_linux").exists():
        problems.append("GRUB's 10_linux is still there; it makes entries for bare kernels")
    return problems


def _verify_tpm_binding(state: dict, crypttab: str, menu: str, cmdline: str) -> list[str]:
    """What only a system the TPM opens has: the options that ask the TPM, the
    keys, the enrolment key, and a boot menu locked against editing."""
    problems: list[str] = []
    for option in ("tpm2-device=auto", "tpm2-measure-pcr=yes"):
        if option not in crypttab:
            problems.append(f"/etc/crypttab lacks {option}")
        if option not in cmdline:
            problems.append(f"the kernel images' command line lacks {option}")
    for public, private in ((PCR_PUBLIC_KEY, PCR_PRIVATE_KEY), (PCR_SYSTEM_PUBLIC_KEY, PCR_SYSTEM_PRIVATE_KEY)):
        if not (TARGET / public).is_file():
            problems.append(f"/{public} is missing")
        if not (TARGET / private).is_file() or (TARGET / private).stat().st_mode & 0o077:
            problems.append(f"/{private} is missing or readable by others than root")
    key = TARGET / TPM_KEY
    if not key.exists() or key.stat().st_mode & 0o077:
        problems.append(f"/{TPM_KEY} is missing or readable by others than root")
    else:
        try:
            run(["cryptsetup", "open", "--test-passphrase", f"--key-file={key}", state["root_device"]])
        except InstallError:
            problems.append(f"/{TPM_KEY} does not open the volume")
    if TPM_KEY_STAGE.exists():
        problems.append("the key for the TPM is still in memory")
    # Locked against editing, open to start.
    if 'set superusers="oboro"' not in menu:
        problems.append("the boot menu can be edited")
    if not re.search(r"^menuentry '[^']*' .*--unrestricted", menu, re.M):
        problems.append("the boot menu's entries ask for a password")
    return problems


def _signed(path: str) -> bool:
    """Whether a file inside the installed system is signed with its key."""
    try:
        run(["chroot", TARGET, "sbverify", "--cert", f"/{SECUREBOOT_KEYS}/MOK.crt", path])
        return True
    except InstallError:
        return False


def _has_signature(path: str) -> bool:
    """Whether a file inside the installed system carries any signature."""
    return bool(re.search(r"^signature \d", run(["chroot", TARGET, "sbverify", "--list", path], check=False), re.M))


def fingerprint(text: str) -> str:
    """The hex digits of a "SHA1 Fingerprint: ab:cd:.." or "sha1 Fingerprint=AB:CD.." line."""
    return re.sub(r"[^0-9a-f]", "", text.split("=" if "=" in text else ":", 1)[-1].lower())


def verify_boot_chain() -> list[str]:
    """Read the boot chain back the way the firmware and shim will see it.
    Returns what is wrong, as sentences; empty on BIOS."""
    state = load_state()
    boot = state.get("bootloader") or {}
    if state["firmware"] != Firmware.UEFI.value or not boot.get("loader_directory"):
        return []
    problems: list[str] = []
    directory = TARGET / "boot/efi" / boot["loader_directory"]
    shim = directory / ("BOOTX64.EFI" if boot["loader_directory"] == "EFI/BOOT" else "shimx64.efi")
    try:
        if shim.read_bytes() != (TARGET / "usr/share/shim/BOOTX64.EFI").read_bytes():
            problems.append(f"{shim.name} on the ESP is not the shim Microsoft signed")
    except OSError:
        problems.append(f"there is no {shim.name} on the ESP")
    for name in ("mmx64.efi", "grubx64.efi", ENROL_FILE):
        if not (directory / name).is_file():
            problems.append(f"{name} is missing on the ESP")
    if (directory / "fbx64.efi").exists():
        problems.append("a fallback loader is on the ESP; it would write firmware boot entries")
    inside = f"/boot/efi/{boot['loader_directory']}/grubx64.efi"
    if (directory / "grubx64.efi").is_file() and not _signed(inside):
        problems.append("GRUB is not signed with this computer's key")
    # An encrypted system starts from signed kernel images only: no bare
    # kernel may start, and GRUB has nothing to start one with.
    uki = bool(state.get("uki"))
    if uki and (directory / "grubx64.efi").is_file() and b"Load Linux." in (directory / "grubx64.efi").read_bytes():
        problems.append("GRUB has its linux command; it could start a kernel with any initramfs")
    kernels = sorted(p.name for p in (TARGET / "boot").glob("kernel-*") if not p.name.endswith(".old"))
    if not kernels:
        problems.append("there is no kernel in /boot")
    for name in kernels:
        if uki:
            image = UKI_DIR / f"oboro-{name[len('kernel-'):]}.efi"
            if _has_signature(f"/boot/{name}"):
                problems.append(f"the bare kernel {name} is signed; it could be started with any command line")
            if not (TARGET / image).is_file():
                problems.append(f"there is no kernel image /{image}")
            elif not _signed(f"/{image}"):
                problems.append(f"the kernel image /{image} is not signed with this computer's key")
        elif not _signed(f"/boot/{name}"):
            problems.append(f"the kernel {name} is not signed with this computer's key")
    # shim refuses a boot loader signed with a key that is marked for kernel
    # modules only; the key would be enrolled and still start nothing.
    usage = run(["openssl", "x509", "-in", TARGET / SECUREBOOT_KEYS / "MOK.crt", "-noout",
                 "-ext", "extendedKeyUsage"], check=False)
    if MODULE_SIGNING_ONLY in usage or "Code Signing" not in usage:
        problems.append("the key is not one shim accepts for boot loaders")
    secure = state.get("secure_boot") or {}
    if secure.get("enrolment") == "queued":
        cert = TARGET / SECUREBOOT_KEYS / "MOK.crt"
        mine = fingerprint(run(["openssl", "x509", "-in", cert, "-noout", "-fingerprint", "-sha1"],
                               check=False).strip())
        pending = [fingerprint(l) for l in run(["mokutil", "--list-new"], check=False).splitlines()
                   if "fingerprint" in l.lower()]
        if not mine or mine not in pending:
            problems.append("the key is not waiting for its enrolment at the next start")
    if boot.get("writes_firmware_entry"):
        listing = run(["efibootmgr", "--verbose"], check=False).lower()
        if boot["loader"].lower() not in listing:
            problems.append("no firmware boot entry starts shim")
    return problems


def _namespace(pid_dir: Path) -> str:
    try:
        return os.readlink(pid_dir / "ns/mnt")
    except OSError:
        return pid_dir.name


def _mounts_by_namespace(proc: Path = Path("/proc")):
    """(process directory, its mountinfo lines) for one process in each mount
    namespace other than this process's own."""
    own = _namespace(proc / "self")
    seen = {own}
    for info in sorted(proc.glob("[0-9]*/mountinfo"), key=lambda p: int(p.parent.name)):
        namespace = _namespace(info.parent)
        if namespace in seen:
            continue
        try:
            lines = info.read_text().splitlines()
        except OSError:
            continue
        seen.add(namespace)
        yield info.parent, lines


def mounted_elsewhere(source: str, proc: Path = Path("/proc")) -> list[str]:
    """The other mount namespaces in which ``source`` is still mounted, one
    line each: the first process found in it and where it has the volume."""
    names = {source, str(Path(source).resolve())}
    found = []
    for pid_dir, lines in _mounts_by_namespace(proc):
        for line in lines:
            head, _, tail = line.partition(" - ")
            fields, info = tail.split(), head.split()
            if len(fields) >= 2 and len(info) >= 5 and fields[1] in names:
                try:
                    comm = (pid_dir / "comm").read_text().strip()
                except OSError:
                    comm = "?"
                found.append(f"{comm} ({pid_dir.name}) has it at {info[4]}")
                break
    return found


def namespaces_with(mountpoint: Path, proc: Path = Path("/proc")) -> list[str]:
    """One process (its pid) for each other mount namespace that still has
    something mounted at or below ``mountpoint``."""
    top = str(mountpoint).rstrip("/")
    pids = []
    for pid_dir, lines in _mounts_by_namespace(proc):
        for line in lines:
            info = line.partition(" - ")[0].split()
            if len(info) >= 5 and (info[4] == top or info[4].startswith(top + "/")):
                pids.append(pid_dir.name)
                break
    return pids


def _unmount_copies() -> None:
    """Detach the copies of the target that other mount namespaces still hold.

    Services that run in a mount namespace of their own (udevd, logind,
    NetworkManager, fwupd ...) get a copy of every mount made while they run,
    the target included. Unmounting the target here reaches those copies,
    except where /dev, /sys and /run were bound into it: they are made slaves
    by mount_api(), so that unmounting them leaves the live system's own in
    place, and a slave's unmount is not passed on. Their copies stay, keep the
    copy of the target mounted, and with it the disk: an encrypted volume
    could not be closed. Detached lazily, in each namespace that has one."""
    for pid in namespaces_with(TARGET):
        run(["nsenter", f"--mount=/proc/{pid}/ns/mnt", "umount", "--recursive", "--lazy", str(TARGET)],
            check=False)


def _release(state: dict) -> list[str]:
    """Unmount the target and remove the write blocks. Never raises."""
    problems: list[str] = []
    if TARGET.is_mount() or any(TARGET.glob("*")):
        run(["sync"], check=False)
        try:
            run(["umount", "--recursive", TARGET])
        except InstallError as exc:
            problems.append(str(exc))
        else:
            _unmount_copies()
    if state.get("crypt_open"):
        # Closed again so that nothing is left open on the disk; a volume that
        # never got opened is nothing to close.
        if Path(f"/dev/mapper/{CRYPT_NAME}").exists():
            try:
                run(["cryptsetup", "close", CRYPT_NAME])
            except InstallError as exc:
                problems.append(str(exc))
                for holder in mounted_elsewhere(f"/dev/mapper/{CRYPT_NAME}"):
                    log(f"still mounted: {holder}")
        state["crypt_open"] = False
        save_state(state)
    if state.get("locked"):
        for command in unlock_commands(_plan_from_state(state)):
            try:
                run(command)
            except InstallError as exc:
                problems.append(str(exc))
        state["locked"] = False
        save_state(state)
    return problems


def finish() -> dict:
    """Close the installation and prove that nothing else was changed."""
    state = load_state()

    # Keep the backups and the log with the installed system.
    keep = TARGET / "var/lib/oboro-installer"
    kept = True
    try:
        keep.mkdir(parents=True, exist_ok=True)
        shutil.copytree(STATE_DIR / "backup", keep / "backup", dirs_exist_ok=True)
        shutil.copy(LOG_FILE, keep / "install.log")
    except OSError as exc:
        kept = False
        log(f"could not keep the backups: {exc}")

    findings: list[str] = []
    # Checked while the write blocks are still in place.
    now: dict[str, dict] = {}
    for disk in {d.path for d in scan().disks}:
        now.update(_table_entries(disk))
    for node, before in state["protected"].items():
        if now.get(node) != before:
            findings.append(f"partition {node} changed: {before} -> {now.get(node)}")
    for node, planned in (state.get("shrunk") or {}).items():
        if now.get(node) != planned:
            findings.append(f"partition {node} is not what it was to be shrunk to: "
                            f"{planned} -> {now.get(node)}")
    if Scenario(state["request"]["scenario"]).isolated and state["firmware_entries"] is not None:
        if _firmware_entries() != state["firmware_entries"]:
            findings.append("firmware boot entries changed during an isolated installation")

    findings += _release(state)
    state["verified"] = not findings
    state["findings"] = findings
    save_state(state)
    if findings:
        # The target is unmounted by now: the copy beside the installed system
        # cannot be reached from here. The one in memory can, and is the one to
        # name; it is gone when the computer restarts.
        run_dir = Path(state.get("backup_dir") or STATE_DIR / "backup")
        message = ("the installation finished, but a safety check failed: " + "; ".join(findings)
                   + f".\n\n{backup_note(run_dir)}")
        if kept:
            message += " A second copy is in /var/lib/oboro-installer/backup of the installed system."
        raise InstallError(message)
    return state


def abort() -> list[str]:
    """Undo what can be undone after a failure: unmount and unlock."""
    try:
        state = load_state()
    except InstallError:
        return []
    return _release(state)
