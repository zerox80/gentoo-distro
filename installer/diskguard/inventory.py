"""Read-only inventory of the machine's block devices.

Everything here only *reads*: the inventory is built from ``lsblk --json`` and
never opens a device for writing. The rest of diskguard takes its decisions
from this picture, so the classification below is deliberately conservative:
when in doubt a partition counts as "somebody else's data".
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field

LSBLK_COLUMNS = (
    "NAME,PATH,TYPE,TRAN,RM,HOTPLUG,RO,SIZE,MODEL,SERIAL,WWN,FSTYPE,PTTYPE,PARTTYPE,PARTLABEL,MOUNTPOINTS"
)

# GPT partition type GUIDs (lower case) and their MBR counterparts.
ESP_TYPES = {"c12a7328-f81f-11d2-ba4b-00a0c93ec93b", "0xef"}
MSR_TYPES = {"e3c9e316-0b5c-4db8-817d-f92df00215ae"}
MS_BASIC_DATA_TYPES = {"ebd0a0a2-b9e5-4433-87c0-68b6b72699c7", "0x7"}
WINDOWS_RECOVERY_TYPES = {"de94bba4-06d1-4d40-a16a-bfd50179d6ac", "0x27"}

# Virtual devices that are never an installation target and hold no user data.
_IGNORED_NAME_PREFIXES = ("zram", "ram", "loop", "nbd", "fd")

# Where dracut mounts the medium the live system was started from. The shipped
# ISO is a hybrid image: its ISO 9660 volume starts at the beginning of the
# whole device and no partition carries that signature, so on a USB stick this
# mount sits on the disk node itself, not on a partition.
LIVE_MEDIUM_MOUNT = "/run/initramfs/live"

# Where a desktop session mounts the disks a user plugs in (or mounts by hand).
# Such a mount is not "the running system": the installer unmounts it before it
# writes. Every other mount point (/, /boot, /home, swap, the live medium, ...)
# means the disk is in use and is never a target. Anything not recognised here
# counts as the running system, so a surprise can only make us more careful.
_USER_MOUNT_ROOTS = ("/run/media", "/media", "/mnt")


def is_user_mount(mountpoint: str) -> bool:
    return any(mountpoint == root or mountpoint.startswith(root + "/")
               for root in _USER_MOUNT_ROOTS)


def _flag(value) -> bool:
    """lsblk prints booleans as true/false (new) or "1"/"0" (old util-linux)."""
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true"}


@dataclass(frozen=True)
class Partition:
    path: str
    disk: str
    size: int
    fstype: str = ""
    parttype: str = ""
    label: str = ""
    read_only: bool = False
    mountpoints: tuple[str, ...] = ()

    @property
    def is_esp(self) -> bool:
        return self.parttype in ESP_TYPES

    @property
    def is_msr(self) -> bool:
        return self.parttype in MSR_TYPES

    @property
    def is_bitlocker(self) -> bool:
        return self.fstype.lower() == "bitlocker"

    @property
    def is_windows_recovery(self) -> bool:
        return self.parttype in WINDOWS_RECOVERY_TYPES

    @property
    def is_windows_data(self) -> bool:
        """An NTFS or BitLocker volume, i.e. where Windows and its files live."""
        return self.is_bitlocker or self.fstype.lower() == "ntfs"

    @property
    def is_windows(self) -> bool:
        return self.is_msr or self.is_windows_recovery or self.is_windows_data

    @property
    def is_mounted(self) -> bool:
        return bool(self.mountpoints)

    @property
    def is_in_use(self) -> bool:
        """Mounted somewhere other than where a desktop session mounts disks."""
        return any(not is_user_mount(m) for m in self.mountpoints)

    @property
    def is_protected(self) -> bool:
        """Partitions the installer must never modify unless the user wipes the
        whole disk on purpose. The ESP is listed too: it may gain our own
        directory, but it is never formatted, resized or deleted."""
        return self.is_esp or self.is_windows


@dataclass(frozen=True)
class Disk:
    path: str
    size: int
    transport: str = ""
    removable: bool = False
    hotplug: bool = False
    read_only: bool = False
    fstype: str = ""
    partitions: tuple[Partition, ...] = ()
    model: str = ""
    # Mounts of the disk node itself and of devices stacked directly on it
    # (a file system on the whole disk, a whole-disk LUKS or LVM). Mounts of
    # partitions are on the partitions.
    mountpoints: tuple[str, ...] = ()
    # Partition table type as lsblk reports it ("gpt", "dos"); empty if unknown.
    table: str = ""
    # What the drive says about itself, for telling it from another one that is
    # plugged in later and gets the same /dev name. Either may be empty.
    serial: str = ""
    wwn: str = ""

    @property
    def identity(self) -> str:
        """The drive, not its name: a /dev name goes to whichever disk turns up
        next when this one is unplugged. A disk that states neither a serial
        number nor a WWN is told apart by model and size only."""
        return "|".join((self.serial, self.wwn, self.model, str(self.size)))

    @property
    def is_external(self) -> bool:
        """USB, card readers and hot-pluggable bays. Thunderbolt enclosures show
        up as hotplug NVMe. A misdetection can only make us *more* careful: an
        external disk is always installed in isolated mode."""
        return self.transport == "usb" or self.removable or self.hotplug

    @property
    def has_windows(self) -> bool:
        return any(p.is_windows for p in self.partitions)

    @property
    def has_bitlocker(self) -> bool:
        return any(p.is_bitlocker for p in self.partitions)

    @property
    def has_data(self) -> bool:
        return bool(self.partitions) or bool(self.fstype)

    @property
    def all_mountpoints(self) -> tuple[str, ...]:
        return self.mountpoints + tuple(m for p in self.partitions for m in p.mountpoints)

    @property
    def system_mounts(self) -> tuple[str, ...]:
        return tuple(m for m in self.all_mountpoints if not is_user_mount(m))

    @property
    def user_mounts(self) -> tuple[str, ...]:
        """Mounts the installer may undo itself: see ``is_user_mount``."""
        return tuple(m for m in self.all_mountpoints if is_user_mount(m))

    @property
    def is_live_medium(self) -> bool:
        return LIVE_MEDIUM_MOUNT in self.all_mountpoints

    @property
    def is_in_use(self) -> bool:
        """True for the disk we are running from: the live medium or the host
        system. A mount by the user's desktop does not count, see ``user_mounts``."""
        return bool(self.system_mounts)

    @property
    def table_label(self) -> str:
        return {"gpt": "GPT", "dos": "MBR", "": "unknown"}.get(self.table, self.table.upper())

    @property
    def in_use_reason(self) -> str:
        if self.is_live_medium:
            return "the installation medium this computer was started from"
        return "the system you are running now (mounted at " + ", ".join(self.system_mounts) + ")"

    @property
    def esps(self) -> tuple[Partition, ...]:
        return tuple(p for p in self.partitions if p.is_esp)


@dataclass(frozen=True)
class Inventory:
    disks: tuple[Disk, ...] = field(default_factory=tuple)

    def disk(self, path: str) -> Disk | None:
        return next((d for d in self.disks if d.path == path), None)

    def partition(self, path: str) -> Partition | None:
        for disk in self.disks:
            for part in disk.partitions:
                if part.path == path:
                    return part
        return None

    def disk_of(self, path: str) -> Disk | None:
        """The disk a device path belongs to (accepts disk or partition paths)."""
        if self.disk(path):
            return self.disk(path)
        part = self.partition(path)
        return self.disk(part.disk) if part else None

    @property
    def has_bitlocker(self) -> bool:
        return any(d.has_bitlocker for d in self.disks)

    @property
    def has_windows(self) -> bool:
        return any(d.has_windows for d in self.disks)

    def may_boot_other_windows(self, disk: Disk) -> bool:
        """Erasing this disk could take away the boot files of a Windows that
        lives on another disk. Windows' boot manager sits in an EFI system
        partition, and not always in the one on its own disk. What an ESP
        holds is not in the inventory, so any ESP on ``disk`` counts."""
        return bool(disk.esps) and any(
            d.has_windows for d in self.disks if d.path != disk.path)


def _mountpoints(node: dict) -> tuple[str, ...]:
    raw = node.get("mountpoints")
    if raw is None:
        raw = [node.get("mountpoint")]
    return tuple(m for m in raw if m)


def _collect_partitions(node: dict, disk_path: str) -> list[Partition]:
    """Flatten the lsblk tree. Mounts of stacked devices (LUKS, LVM, RAID) are
    credited to the partition underneath so that "in use" is detected."""
    parts: list[Partition] = []
    for child in node.get("children") or []:
        if child.get("type") != "part":
            continue
        nested: list[str] = []
        stack = list(child.get("children") or [])
        while stack:
            inner = stack.pop()
            nested.extend(_mountpoints(inner))
            stack.extend(inner.get("children") or [])
        parts.append(
            Partition(
                path=child.get("path") or f"/dev/{child['name']}",
                disk=disk_path,
                size=int(child.get("size") or 0),
                fstype=child.get("fstype") or "",
                parttype=(child.get("parttype") or "").lower(),
                label=child.get("partlabel") or "",
                read_only=_flag(child.get("ro")),
                mountpoints=_mountpoints(child) + tuple(nested),
            )
        )
    return parts


def _disk_level_mounts(node: dict) -> tuple[str, ...]:
    """Mounts on the disk node itself and on non-partition devices stacked
    directly on it. This is where the live medium shows up."""
    found = list(_mountpoints(node))
    stack = [c for c in node.get("children") or [] if c.get("type") != "part"]
    while stack:
        inner = stack.pop()
        found.extend(_mountpoints(inner))
        stack.extend(inner.get("children") or [])
    return tuple(found)


def from_lsblk_json(text: str) -> Inventory:
    disks: list[Disk] = []
    for node in json.loads(text).get("blockdevices", []):
        name = node.get("name", "")
        if node.get("type") != "disk" or name.startswith(_IGNORED_NAME_PREFIXES):
            continue
        path = node.get("path") or f"/dev/{name}"
        disks.append(
            Disk(
                path=path,
                size=int(node.get("size") or 0),
                transport=(node.get("tran") or "").lower(),
                removable=_flag(node.get("rm")),
                hotplug=_flag(node.get("hotplug")),
                read_only=_flag(node.get("ro")),
                fstype=node.get("fstype") or "",
                partitions=tuple(_collect_partitions(node, path)),
                model=(node.get("model") or "").strip(),
                mountpoints=_disk_level_mounts(node),
                table=(node.get("pttype") or "").lower(),
                serial=(node.get("serial") or "").strip(),
                wwn=(node.get("wwn") or "").strip(),
            )
        )
    return Inventory(tuple(disks))


def scan() -> Inventory:
    """Inventory of the running machine. Needs no root and writes nothing."""
    out = subprocess.run(
        ["lsblk", "--json", "--bytes", "--output", LSBLK_COLUMNS],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return from_lsblk_json(out)
