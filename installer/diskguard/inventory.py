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
    "NAME,PATH,TYPE,TRAN,RM,HOTPLUG,RO,SIZE,MODEL,FSTYPE,PARTTYPE,PARTLABEL,MOUNTPOINTS"
)

# GPT partition type GUIDs (lower case) and their MBR counterparts.
ESP_TYPES = {"c12a7328-f81f-11d2-ba4b-00a0c93ec93b", "0xef"}
MSR_TYPES = {"e3c9e316-0b5c-4db8-817d-f92df00215ae"}
MS_BASIC_DATA_TYPES = {"ebd0a0a2-b9e5-4433-87c0-68b6b72699c7", "0x7"}
WINDOWS_RECOVERY_TYPES = {"de94bba4-06d1-4d40-a16a-bfd50179d6ac", "0x27"}

# Virtual devices that are never an installation target and hold no user data.
_IGNORED_NAME_PREFIXES = ("zram", "ram", "loop", "nbd", "fd")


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
    def is_in_use(self) -> bool:
        """True for the disk we are running from (live medium or host system)."""
        return any(p.is_mounted for p in self.partitions)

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
